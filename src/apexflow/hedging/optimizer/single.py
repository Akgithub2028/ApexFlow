from typing import List, Dict, Optional
import uuid
from apexflow.hedging.models import HedgeRequirement, HedgePlan, HedgeAllocation
from apexflow.hedging.venues.market_state import VenueMarketState, VenueHealth
from apexflow.hedging.costs.calculator import CostCalculator

class SingleVenueOptimizer:
    def __init__(self, cost_calculator: CostCalculator):
        self.cost_calculator = cost_calculator
        
    def optimize(self, 
                 req: HedgeRequirement, 
                 states: Dict[str, VenueMarketState], 
                 healths: Dict[str, VenueHealth],
                 reference_price: float) -> Optional[HedgePlan]:
                 
        best_plan: Optional[HedgePlan] = None
        
        for venue, state in states.items():
            h = healths.get(venue)
            if not h or not h.is_executable:
                continue
                
            cost = self.cost_calculator.calculate_expected_cost(
                state=state,
                quantity=req.required_quantity,
                side=req.side,
                urgency=req.urgency,
                reference_price=reference_price
            )
            
            if not cost:
                continue
                
            plan = HedgePlan(
                hedge_id=req.hedge_id,
                timestamp_ns=req.timestamp_ns,
                asset=req.asset,
                allocations=[HedgeAllocation(venue, state.instrument, req.required_quantity)],
                side=req.side,
                expected_execution_price=cost.execution_price,
                expected_cost=cost.total_cost,
                expected_fees=cost.fee_cost,
                expected_slippage=cost.slippage_cost,
                expected_latency_penalty=cost.latency_penalty,
                score=cost.total_cost,
                reason=f"Selected {venue} single venue"
            )
            
            if best_plan is None or plan.score < best_plan.score:
                best_plan = plan
                
        return best_plan
