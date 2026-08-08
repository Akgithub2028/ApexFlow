#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "apexflow/orderbook/L2OrderBook.hpp"

namespace py = pybind11;

PYBIND11_MODULE(apexflow_cpp, m) {
    m.doc() = "ApexFlow C++ Performance Backend";

    py::class_<apexflow::orderbook::Update>(m, "Update")
        .def(py::init<int, int, bool>())
        .def_readwrite("price_ticks", &apexflow::orderbook::Update::price_ticks)
        .def_readwrite("qty_lots", &apexflow::orderbook::Update::qty_lots)
        .def_readwrite("is_bid", &apexflow::orderbook::Update::is_bid);

    py::class_<apexflow::orderbook::L2OrderBook>(m, "L2OrderBook")
        .def(py::init<>())
        .def("apply_update", &apexflow::orderbook::L2OrderBook::apply_update,
             py::arg("price_ticks"), py::arg("qty_lots"), py::arg("is_bid"))
        .def("apply_batch", &apexflow::orderbook::L2OrderBook::apply_batch,
             py::arg("updates"))
        .def("best_bid", &apexflow::orderbook::L2OrderBook::best_bid)
        .def("best_ask", &apexflow::orderbook::L2OrderBook::best_ask)
        .def("mid_price", &apexflow::orderbook::L2OrderBook::mid_price)
        .def("spread", &apexflow::orderbook::L2OrderBook::spread)
        .def("bid_depth", &apexflow::orderbook::L2OrderBook::bid_depth)
        .def("ask_depth", &apexflow::orderbook::L2OrderBook::ask_depth);
}
