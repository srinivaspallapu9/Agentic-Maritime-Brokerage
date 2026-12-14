from decimal import Decimal
from typing import Optional
from sqlalchemy.orm import Session

from app.agents.margin_agent.margin_models import (
    MarginPolicyConfig,
    MarginRequest,
    MarginResult,
    MarginStatus,
)
from app.agents.margin_agent.margin_optimizer import optimize_margin


class MarginException(Exception):
    def __init__(self, status: MarginStatus, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


class MarginOptimizationAgent:
    """
    Autonomous Margin Optimization Agent for FreightQuote AI.
    Calculates recommended commercial selling price, brokerage profit, and actual margin
    using verified operating cost and authoritative admin margin policy.
    """

    @staticmethod
    def load_active_policy(db: Optional[Session] = None) -> Optional[MarginPolicyConfig]:
        if db is None:
            return None
        try:
            from app.models.pricing import MarginPolicy
            policy_row = db.query(MarginPolicy).order_by(MarginPolicy.updated_at.desc()).first()
            if policy_row:
                return MarginPolicyConfig(
                    min_margin_percent=Decimal(str(policy_row.min_margin_percent)),
                    max_margin_percent=(
                        Decimal(str(policy_row.max_margin_percent))
                        if policy_row.max_margin_percent is not None
                        else None
                    ),
                )
        except Exception:
            return None
        return None

    @classmethod
    def optimize_margin(
        cls,
        request: MarginRequest,
        db: Optional[Session] = None,
    ) -> MarginResult:
        agent = cls()
        return agent.evaluate(request=request, db=db)

    def evaluate(
        self,
        request: MarginRequest,
        db: Optional[Session] = None,
    ) -> MarginResult:
        policy = request.policy if request.policy is not None else self.load_active_policy(db=db)
        return optimize_margin(
            route_id=request.route_id,
            operating_cost_usd=request.adjusted_operating_cost_usd,
            target_margin_percent=request.target_margin_percent,
            container_quantity=request.container_quantity,
            pricing_id=request.pricing_id,
            policy=policy,
        )
