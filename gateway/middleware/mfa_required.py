# ============================================================
# NEW FILE — Create this file at:
# gateway/middleware/mfa_required.py
# ============================================================
from functools import wraps
from fastapi import HTTPException, Depends

PLANS_REQUIRING_MFA = {'solo', 'pro', 'enterprise'}

def require_mfa(func):
    """Decorator for routes that require MFA-verified tokens."""
    @wraps(func)
    async def wrapper(*args, current_user=None, **kwargs):
        if current_user:
            plan = current_user.get('plan', 'free')
            if plan in PLANS_REQUIRING_MFA and not current_user.get('mfa_verified', False):
                raise HTTPException(
                    status_code=403,
                    detail={
                        'error': 'mfa_required',
                        'message': 'This action requires MFA verification.',
                        'action': 'Complete MFA at POST /api/v1/auth/mfa/verify',
                    }
                )
        return await func(*args, current_user=current_user, **kwargs)
    return wrapper

async def mfa_verified(current_user: dict = None):
    """FastAPI Depends() version of MFA check."""
    if current_user:
        plan = current_user.get('plan', 'free')
        if plan in PLANS_REQUIRING_MFA and not current_user.get('mfa_verified', False):
            raise HTTPException(status_code=403, detail='MFA verification required')
    return current_user