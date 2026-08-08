#pragma once

#include <map>
#include <vector>
#include <cstdint>
#include <stdexcept>
#include <optional>

namespace apexflow {
namespace orderbook {

struct Update {
    int price_ticks;
    int qty_lots;
    bool is_bid;
};

class L2OrderBook {
public:
    L2OrderBook() = default;

    void apply_update(int price_ticks, int qty_lots, bool is_bid);
    void apply_batch(const std::vector<Update>& updates);

    std::optional<int> best_bid() const;
    std::optional<int> best_ask() const;
    
    std::optional<double> mid_price() const;
    std::optional<int> spread() const;

    long long bid_depth() const;
    long long ask_depth() const;

private:
    std::map<int, int, std::greater<int>> bids_;
    std::map<int, int> asks_;
};

} // namespace orderbook
} // namespace apexflow
