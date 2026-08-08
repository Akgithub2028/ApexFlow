from typing import List, Dict, Optional, Tuple
from itertools import combinations
from apexflow.hedging.models import HedgeRequirement, HedgePlan, HedgeAllocation
from apexflow.hedging.venues.market_state import VenueMarketState, VenueHealth
from apexflow.hedging.costs.calculator import CostCalculator

class SplitVenueOptimizer:
    def __init__(self, cost_calculator: CostCalculator):
        self.cost_calculator = cost_calculator
        
    def optimize(self, 
                 req: HedgeRequirement, 
                 states: Dict[str, VenueMarketState], 
                 healths: Dict[str, VenueHealth],
                 reference_price: float) -> Optional[HedgePlan]:
                 
        valid_venues = []
        for v, h in healths.items():
            if h.is_executable and v in states:
                valid_venues.append(v)
                
        if not valid_venues:
            return None
            
        best_plan: Optional[HedgePlan] = None
        
        candidate_allocations = []
        
        for v in valid_venues:
            candidate_allocations.append([(v, 1.0)])
            
        if len(valid_venues) >= 2:
            for v1, v2 in combinations(valid_venues, 2):
                candidate_allocations.append([(v1, 0.5), (v2, 0.5)])
                
        if len(valid_venues) >= 3:
            for v1, v2, v3 in combinations(valid_venues, 3):
                candidate_allocations.append([(v1, 1/3), (v2, 1/3), (v3, 1/3)])
                
        for alloc_scheme in candidate_allocations:
            total_cost = 0.0
            total_fees = 0.0
            total_slippage = 0.0
            total_latency = 0.0
            exec_prices = []
            allocs = []
            
            valid = True
            for venue, weight in alloc_scheme:
                qty = req.required_quantity * weight
                state = states[venue]
                
                cost = self.cost_calculator.calculate_expected_cost(
                    state=state, quantity=qty, side=req.side, urgency=req.urgency, reference_price=reference_price
                )
                
                if not cost:
                    valid = False
                    break
                    
                # Cost breakdowns are per-unit or totals based on implementation
                # The model uses PriceCost, FeeCost (per unit or total?).
                # In cost calculator: fee_cost = total_fees / quantity -> Cost per unit!
                # Price cost is per unit!
                # So we weight them by allocation fraction to get the aggregate per-unit cost of the total order
                
                total_cost += cost.total_cost * weight
                total_fees += cost.fee_cost * weight
                total_slippage += cost.slippage_cost * weight
                total_latency += cost.latency_penalty * weight
                exec_prices.append(cost.execution_price * weight)
                
                allocs.append(HedgeAllocation(venue, state.instrument, qty))
                
            if not valid:
                continue
                
            plan = HedgePlan(
                hedge_id=req.hedge_id,
                timestamp_ns=req.timestamp_ns,
                asset=req.asset,
                allocations=allocs,
                side=req.side,
                expected_execution_price=sum(exec_prices),
                expected_cost=total_cost,
                expected_fees=total_fees,
                expected_slippage=total_slippage,
                expected_latency_penalty=total_latency,
                score=total_cost,
                reason=f"Selected split {len(alloc_scheme)} venues"
            )
            
            if best_plan is None or plan.score < best_plan.score:
                best_plan = plan
                
        return best_plan
