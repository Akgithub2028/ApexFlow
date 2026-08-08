from typing import List, Optional
import dataclasses
from apexflow.market_making.models import MarketState, Quote
from apexflow.market_making.base import MarketMakerStrategy
from apexflow.market_making.risk.gate import RiskGate
from apexflow.market_making.quoting.refresh import QuoteRefreshPolicy

class QuoteEvaluator:
    def __init__(self, 
                 strategy: MarketMakerStrategy,
                 risk_gate: RiskGate,
                 refresh_policy: QuoteRefreshPolicy):
        self.strategy = strategy
        self.risk_gate = risk_gate
        self.refresh_policy = refresh_policy
        
        self.current_quote: Optional[Quote] = None
        self.quote_history: List[Quote] = []
        
    def process_state(self, state: MarketState):
        self.strategy.update_market_state(state)
        
        if self.refresh_policy.should_refresh(self.current_quote, state):
            new_quote = self.strategy.generate_quote()
            
            if new_quote:
                is_valid, reason = self.risk_gate.evaluate(new_quote, state)
                if not is_valid:
                    new_quote = dataclasses.replace(new_quote, status="REJECTED", rejection_reason=reason)
                else:
                    new_quote = dataclasses.replace(new_quote, status="ACTIVE")
                
                self.current_quote = new_quote
                self.quote_history.append(new_quote)
                
    def get_quotes_dataframe(self):
        import polars as pl
        if not self.quote_history:
            return pl.DataFrame()
            
        dicts = []
        for q in self.quote_history:
            d = dataclasses.asdict(q)
            # flatten diagnostics
            diag = d.pop('diagnostics')
            d.update(diag)
            dicts.append(d)
            
        return pl.DataFrame(dicts)
