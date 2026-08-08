#include "apexflow/orderbook/L2OrderBook.hpp"

namespace apexflow {
namespace orderbook {

void L2OrderBook::apply_update(int price_ticks, int qty_lots, bool is_bid) {
    if (is_bid) {
        if (qty_lots <= 0) {
            bids_.erase(price_ticks);
        } else {
            bids_[price_ticks] = qty_lots;
        }
    } else {
        if (qty_lots <= 0) {
            asks_.erase(price_ticks);
        } else {
            asks_[price_ticks] = qty_lots;
        }
    }
}

void L2OrderBook::apply_batch(const std::vector<Update>& updates) {
    for (const auto& u : updates) {
        apply_update(u.price_ticks, u.qty_lots, u.is_bid);
    }
}

std::optional<int> L2OrderBook::best_bid() const {
    if (bids_.empty()) return std::nullopt;
    return bids_.begin()->first;
}

std::optional<int> L2OrderBook::best_ask() const {
    if (asks_.empty()) return std::nullopt;
    return asks_.begin()->first;
}

std::optional<double> L2OrderBook::mid_price() const {
    auto bb = best_bid();
    auto ba = best_ask();
    if (bb && ba) {
        return (static_cast<double>(*bb) + static_cast<double>(*ba)) / 2.0;
    }
    return std::nullopt;
}

std::optional<int> L2OrderBook::spread() const {
    auto bb = best_bid();
    auto ba = best_ask();
    if (bb && ba) {
        return *ba - *bb;
    }
    return std::nullopt;
}

long long L2OrderBook::bid_depth() const {
    long long depth = 0;
    for (const auto& [price, qty] : bids_) {
        depth += qty;
    }
    return depth;
}

long long L2OrderBook::ask_depth() const {
    long long depth = 0;
    for (const auto& [price, qty] : asks_) {
        depth += qty;
    }
    return depth;
}

} // namespace orderbook
} // namespace apexflow
