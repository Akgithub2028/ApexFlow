class InventoryController:
    def __init__(self, target_inventory: float, max_inventory: float):
        self.target_inventory = target_inventory
        self.max_inventory = max_inventory
        
    def get_inventory_ratio(self, current_inventory: float) -> float:
        """
        Returns normalized inventory [-1, 1].
        -1 = max short
         0 = target
        +1 = max long
        """
        if self.max_inventory <= 0:
            return 0.0
            
        ratio = (current_inventory - self.target_inventory) / self.max_inventory
        return max(-1.0, min(1.0, ratio))
        
    def get_risk_state(self, current_inventory: float) -> str:
        """
        GREEN: Utilization < 50%
        YELLOW: Utilization 50% - 80%
        RED: Utilization > 80%
        BREACH: Utilization >= 100%
        """
        ratio = self.get_inventory_ratio(current_inventory)
        utilization = abs(ratio)
        
        # Epsilon for float comparison
        if utilization >= 0.999999:
            return "BREACH"
        elif utilization > 0.8:
            return "RED"
        elif utilization > 0.5:
            return "YELLOW"
        else:
            return "GREEN"
