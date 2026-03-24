const path = require("path");

const PORT = Number(process.env.PORT || 3000);
const DATA_ROOT =
  process.env.DATA_ROOT ||
  path.join(__dirname, "..", "..", "sap-order-to-cash-dataset", "sap-o2c-data");

module.exports = {
  PORT,
  DATA_ROOT,
};
