from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from services.analytics.agent import AnalyticsAgent
from services.finance.stripe_revenue import stripe_revenue
from services.crm.agent import CRMAgent
from core.llm_strategy.router import llm_complete, TaskComplexity
from infrastructure.websocket.manager import ws_manager
from services.email.sendgrid_client import email_service
from data.repositories.tenant_repo import TenantRepository
from observability.logging.logger import get_logger
import json
import pytz
from datetime import datetime

logger    = get_logger(__name__)
scheduler = AsyncIOScheduler(timezone='UTC')


async def generate_morning_briefing(tenant_id: str, owner_email: str, timezone: str):
    """
    The most important AI-BOS feature.
    Runs every morning at 8 AM in the tenant's local timezone.

    Steps:
    1. Gather real business data — analytics, revenue, HOT leads, stale deals
    2. Gemini generates EXACTLY 3 specific recommendations with real numbers
    3. Push to dashboard via WebSocket — live update
    4. Send morning email briefing to owner via SendGrid
    """
    logger.info(f'Generating morning briefing for tenant {tenant_id}')

    try:
        # ── Step 1: Gather all data ────────────────────────────────────────────
        analytics_data = await AnalyticsAgent().get_dashboard_stats(tenant_id)
        revenue_data   = await stripe_revenue.get_monthly_revenue(months_back=1)
        hot_leads      = await CRMAgent().get_leads_by_score(tenant_id, min_score=75)
        stale_deals    = await CRMAgent().get_stale_leads(tenant_id, days_stale=7)

        # ── Step 2: Gemini generates 3 recommendations with specific numbers ──
        recs_raw = await llm_complete(
            messages=[
                {
                    'role': 'system',
                    'content': (
                        'You are the AI CEO of a business. Analyze data and give EXACTLY 3 recommendations. '
                        'Each must have: PROBLEM (with specific numbers), ACTION (specific not vague), '
                        'IMPACT (revenue or lead estimate), URGENCY (HIGH/MEDIUM/LOW). '
                        'Format as JSON array only. No other text. No markdown. No preamble.'
                    )
                },
                {
                    'role': 'user',
                    'content': (
                        f'Today: {datetime.now().strftime("%A %d %B %Y")}\n'
                        f'Analytics: {json.dumps(analytics_data, default=str)}\n'
                        f'Revenue: {json.dumps(revenue_data, default=str)}\n'
                        f'HOT Leads: {len(hot_leads)} leads ready to close\n'
                        f'Stale Deals: {len(stale_deals)} deals not touched in 7+ days\n'
                        f'Give 3 specific recommendations to improve business today.'
                    )
                }
            ],
            complexity=TaskComplexity.COMPLEX,
            tenant_id=tenant_id
        )

        # Parse safely with fallback
        try:
            recs = json.loads(recs_raw)
        except Exception:
            logger.warning('Could not parse briefing JSON — using fallback')
            recs = [{
                'problem': 'Review dashboard for current state',
                'action':  'Check today\'s pipeline and HOT leads',
                'impact':  'TBD based on review',
                'urgency': 'MEDIUM'
            }]

        # ── Step 3: Push to dashboard via WebSocket ────────────────────────────
        await ws_manager.broadcast(tenant_id, json.dumps({
            'event': 'morning_briefing',
            'data': {
                'date':            datetime.now().strftime('%A, %d %B'),
                'hot_leads':       len(hot_leads),
                'stale_deals':     len(stale_deals),
                'revenue':         revenue_data.get('net_revenue', 0),
                'recommendations': recs
            }
        }))

        # ── Step 4: Send email briefing to owner ──────────────────────────────
        briefing_html = _build_briefing_email(recs, analytics_data, hot_leads, revenue_data)
        await email_service.send_single(
            to_email=owner_email,
            to_name='Business Owner',
            subject=f'Your AI Business Briefing — {datetime.now().strftime("%d %b")}',
            html_body=briefing_html
        )

        logger.info(f'Morning briefing sent successfully for tenant {tenant_id}')

    except Exception as e:
        logger.error(f'Morning briefing failed for {tenant_id}: {e}', exc_info=True)


async def schedule_all_tenants():
    """
    Called from main.py lifespan AFTER worker_manager.start().
    Schedules 8 AM briefing per tenant in their local timezone.
    """
    tenants = await TenantRepository().get_all_active()

    for tenant in tenants:
        tz      = tenant.timezone or 'Asia/Kolkata'
        trigger = CronTrigger(hour=8, minute=0, timezone=pytz.timezone(tz))

        scheduler.add_job(
            generate_morning_briefing,
            trigger=trigger,
            args=[tenant.id, tenant.owner_email, tz],
            id=f'briefing_{tenant.id}',
            replace_existing=True
        )
        logger.info(f'Briefing scheduled for tenant {tenant.id} at 8AM {tz}')

    scheduler.start()
    logger.info(f'Morning briefing scheduler started for {len(tenants)} tenants')


def _build_briefing_email(
    recs:      list,
    analytics: dict,
    hot_leads: list,
    revenue:   dict
) -> str:
    """Build professional HTML morning briefing email."""
    urgency_colors = {
        'HIGH':   '#e85555',
        'MEDIUM': '#e8a83a',
        'LOW':    '#3dd68c'
    }

    rec_html = ''.join([
        f'<div style="margin-bottom:20px;padding:12px;border-left:4px solid '
        f'{urgency_colors.get(r.get("urgency", "MEDIUM"), "#6c8ef7")};background:#f9f9f9;">'
        f'<span style="color:{urgency_colors.get(r.get("urgency", "MEDIUM"), "#6c8ef7")};'
        f'font-weight:bold;text-transform:uppercase;">{r.get("urgency", "MEDIUM")} PRIORITY</span><br>'
        f'<b>Problem:</b> {r.get("problem", "")}<br>'
        f'<b>Action:</b> {r.get("action", "")}<br>'
        f'<b>Expected Impact:</b> {r.get("impact", "")}'
        f'</div>'
        for r in recs
    ])

    return f'''
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;color:#333;">
      <div style="background:#0f1117;padding:20px;text-align:center;">
        <h1 style="color:#3dd68c;margin:0;">AI-BOS</h1>
        <p style="color:#888;margin:4px 0 0;">Daily Business Intelligence</p>
      </div>

      <div style="padding:24px;">
        <h2 style="border-bottom:2px solid #3dd68c;padding-bottom:8px;">
          Good Morning! — {datetime.now().strftime("%A, %d %B %Y")}
        </h2>

        <div style="display:flex;gap:16px;margin:16px 0;">
          <div style="background:#fff3f3;padding:16px;border-radius:8px;flex:1;text-align:center;">
            <div style="font-size:28px;font-weight:bold;color:#e85555;">{len(hot_leads)}</div>
            <div style="font-size:12px;color:#666;">HOT Leads Ready to Close</div>
          </div>
          <div style="background:#f3fff3;padding:16px;border-radius:8px;flex:1;text-align:center;">
            <div style="font-size:28px;font-weight:bold;color:#3dd68c;">${revenue.get("net_revenue", 0):,.2f}</div>
            <div style="font-size:12px;color:#666;">Net Revenue (Last 30 days)</div>
          </div>
        </div>

        <h3>AI Recommendations for Today</h3>
        {rec_html}

        <div style="margin-top:24px;text-align:center;">
          <a href="https://yourdomain.com/dashboard"
             style="background:#3dd68c;color:#fff;padding:12px 24px;border-radius:6px;
                    text-decoration:none;font-weight:bold;">
            View Full Dashboard →
          </a>
        </div>

        <p style="color:#999;font-size:11px;margin-top:24px;text-align:center;">
          AI-BOS Business Operating System ·
          <a href="https://yourdomain.com/unsubscribe" style="color:#999;">Unsubscribe</a>
        </p>
      </div>
    </div>
    '''