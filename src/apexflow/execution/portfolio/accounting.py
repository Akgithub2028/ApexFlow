from dataclasses import dataclass
from typing import Dict

@dataclass
class PortfolioState:
    cash: float
    inventory: float
    initial_capital: float
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    total_fees: float = 0.0
    average_cost: float = 0.0
    
class PortfolioAccounting:
    def __init__(self, initial_capital: float):
        self.state = PortfolioState(
            cash=initial_capital,
            inventory=0.0,
            initial_capital=initial_capital
        )
        
    def process_fill(self, side: str, price: float, quantity: float, fee: float):
        self.state.total_fees += fee
        
        if side.upper() == "BID":
            notional = price * quantity
            self.state.cash -= (notional + fee)
            
            if self.state.inventory < 0:
                cover_qty = min(abs(self.state.inventory), quantity)
                realized = (self.state.average_cost - price) * cover_qty
                self.state.realized_pnl += realized
                
                remaining_buy = quantity - cover_qty
                if remaining_buy > 0:
                    self.state.average_cost = price
            else:
                total_cost = (self.state.inventory * self.state.average_cost) + notional
                self.state.average_cost = total_cost / (self.state.inventory + quantity) if (self.state.inventory + quantity) > 0 else 0
                
            self.state.inventory += quantity
            
        elif side.upper() == "ASK":
            notional = price * quantity
            self.state.cash += (notional - fee)
            
            if self.state.inventory > 0:
                sell_qty = min(self.state.inventory, quantity)
                realized = (price - self.state.average_cost) * sell_qty
                self.state.realized_pnl += realized
                
                remaining_sell = quantity - sell_qty
                if remaining_sell > 0:
                    self.state.average_cost = price
            else:
                total_cost = (abs(self.state.inventory) * self.state.average_cost) + notional
                self.state.average_cost = total_cost / (abs(self.state.inventory) + quantity) if (abs(self.state.inventory) + quantity) > 0 else 0
                
            self.state.inventory -= quantity
            
        if abs(self.state.inventory) < 1e-9:
            self.state.inventory = 0.0
            self.state.average_cost = 0.0
            
    def update_mtm(self, mid_price: float):
        if self.state.inventory > 0:
            self.state.unrealized_pnl = (mid_price - self.state.average_cost) * self.state.inventory
        elif self.state.inventory < 0:
            self.state.unrealized_pnl = (self.state.average_cost - mid_price) * abs(self.state.inventory)
        else:
            self.state.unrealized_pnl = 0.0
            
    def reconcile(self, mid_price: float) -> bool:
        self.update_mtm(mid_price)
        lhs = self.state.cash + (self.state.inventory * mid_price)
        rhs = self.state.initial_capital + self.state.realized_pnl + self.state.unrealized_pnl - self.state.total_fees
        
        return abs(lhs - rhs) < 1e-5
