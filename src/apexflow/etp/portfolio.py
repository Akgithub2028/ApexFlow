from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class ETPConfig:
    name: str
    target_weights: Dict[str, float]
    initial_aum: float
    management_fee_bps: float
    rebalance_threshold: float

@dataclass
class PortfolioState:
    timestamp_ns: int
    cash: float
    shares: Dict[str, float]
    outstanding_etp_shares: float
    nav: float
    inav: float

class ETPPortfolio:
    def __init__(self, config: ETPConfig):
        self.config = config
        self.cash = config.initial_aum
        self.shares = {sym: 0.0 for sym in config.target_weights}
        self.outstanding_etp_shares = 1000.0
        self.last_timestamp_ns = 0
        self._is_initialized = False

    def _accrue_fees(self, current_timestamp_ns: int, prices: Dict[str, float]):
        if self.last_timestamp_ns == 0:
            return
            
        dt_ns = current_timestamp_ns - self.last_timestamp_ns
        if dt_ns <= 0:
            return
            
        years = dt_ns / (365.0 * 24 * 3600 * 1e9)
        fee_rate = (self.config.management_fee_bps / 10000.0)
        fee_amount = self.get_aum(prices) * fee_rate * years
        self.cash -= fee_amount

    def get_aum(self, prices: Dict[str, float]) -> float:
        aum = self.cash
        for sym, share_cnt in self.shares.items():
            if sym in prices and prices[sym] > 0:
                aum += share_cnt * prices[sym]
        return aum

    def get_inav(self, prices: Dict[str, float]) -> float:
        aum = self.get_aum(prices)
        return aum / self.outstanding_etp_shares if self.outstanding_etp_shares > 0 else 0.0
        
    def current_weights(self, prices: Dict[str, float]) -> Dict[str, float]:
        aum = self.get_aum(prices)
        if aum <= 0:
            return {sym: 0.0 for sym in self.config.target_weights}
            
        return {sym: (self.shares.get(sym, 0.0) * prices.get(sym, 0.0)) / aum 
                for sym in self.config.target_weights}

    def needs_rebalance(self, prices: Dict[str, float]) -> bool:
        if not self._is_initialized:
            return True
            
        weights = self.current_weights(prices)
        for sym, target in self.config.target_weights.items():
            current = weights.get(sym, 0.0)
            if abs(current - target) > self.config.rebalance_threshold:
                return True
        return False

    def execute_rebalance(self, prices: Dict[str, float], orderbooks: Dict[str, Any]):
        aum = self.get_aum(prices)
        
        for sym, target_weight in self.config.target_weights.items():
            if sym not in prices or prices[sym] == 0:
                continue
                
            target_value = aum * target_weight
            current_value = self.shares.get(sym, 0.0) * prices[sym]
            value_diff = target_value - current_value
            
            if abs(value_diff) < 1.0: 
                continue
                
            if sym not in orderbooks or not orderbooks[sym]:
                trade_qty = value_diff / prices[sym]
                self.shares[sym] += trade_qty
                self.cash -= value_diff
                continue
                
            ob = orderbooks[sym]
            
            if value_diff > 0:
                remaining_usd = value_diff
                trade_qty = 0.0
                
                bids, asks = ob.depth(50)
                
                for p_ticks, q_lots in asks:
                    if remaining_usd <= 0:
                        break
                    p_float = p_ticks / 100.0
                    q_float = q_lots / 100000.0
                    
                    available_usd = p_float * q_float
                    if available_usd >= remaining_usd:
                        taken_qty = remaining_usd / p_float
                        trade_qty += taken_qty
                        self.cash -= remaining_usd
                        remaining_usd = 0
                    else:
                        trade_qty += q_float
                        self.cash -= available_usd
                        remaining_usd -= available_usd
                        
                self.shares[sym] += trade_qty
                
            else:
                remaining_usd = abs(value_diff)
                trade_qty = 0.0
                
                bids, asks = ob.depth(50)
                for p_ticks, q_lots in bids:
                    if remaining_usd <= 0:
                        break
                    p_float = p_ticks / 100.0
                    q_float = q_lots / 100000.0
                    
                    available_usd = p_float * q_float
                    if available_usd >= remaining_usd:
                        taken_qty = remaining_usd / p_float
                        trade_qty += taken_qty
                        self.cash += remaining_usd
                        remaining_usd = 0
                    else:
                        trade_qty += q_float
                        self.cash += available_usd
                        remaining_usd -= available_usd
                        
                self.shares[sym] -= trade_qty
                
        self._is_initialized = True

    def update(self, current_timestamp_ns: int, prices: Dict[str, float], orderbooks: Dict[str, Any]) -> PortfolioState:
        self._accrue_fees(current_timestamp_ns, prices)
        
        if self.needs_rebalance(prices):
            self.execute_rebalance(prices, orderbooks)
            
        self.last_timestamp_ns = current_timestamp_ns
        inav = self.get_inav(prices)
        
        return PortfolioState(
            timestamp_ns=current_timestamp_ns,
            cash=self.cash,
            shares=self.shares.copy(),
            outstanding_etp_shares=self.outstanding_etp_shares,
            nav=inav, 
            inav=inav
        )
