// Applies the same calibration as bess_platform.py does on import, so the Node parity tests compare the two
// engines in the same state: calib.json in the repository folder by default, BESS_CALIB=<path> for another
// file, BESS_CALIB=none for the pre-bench reference (data-sheet and ASM values only).
const fs = require("fs"), path = require("path");
module.exports = function applyCalibration(B) {
  let p = process.env.BESS_CALIB;
  if (p === undefined) { p = path.join(__dirname, "..", "calib.json"); if (!fs.existsSync(p)) return null; }
  if (["", "none", "0", "off"].includes(p.trim().toLowerCase())) return null;
  B.loadCalibration(JSON.parse(fs.readFileSync(p, "utf8")), path.basename(p));
  return path.basename(p);
};
