const fs=require('fs'),path=require('path');const {quickCalib}=require(require('path').join(__dirname,'quickcal.js'));
const ROOT=require('path').join(__dirname,'..');const D=require('path').join(ROOT,'bench','selftest_synthetic');
const files=fs.readdirSync(D).filter(f=>/^T[14]_.*\.csv$/.test(f)).map(f=>({name:f,text:fs.readFileSync(path.join(D,f),'utf8')}));
const r=quickCalib(files);const py=JSON.parse(fs.readFileSync(require('path').join(ROOT,'bench','selftest_synthetic','selftest_calib.json')));
for(const k of ['Q_cell','R25','soc_gain','R_T_slope']) console.log(k,'js',r.fit[k],'py',py[k],'rel',(r.fit[k]/py[k]-1).toExponential(2));
console.log('synthetic',r.synthetic,'errors',r.errors);
const tv=JSON.parse(fs.readFileSync(D+'/KNOWN_ANSWERS_generator_inputs.json'));console.log('true',tv.R25,tv.Q_cell);
const bad=['Q_cell','R25','soc_gain','R_T_slope'].filter(k=>Math.abs(r.fit[k]/py[k]-1)>1e-9);
console.log(`quick calibration parity: 4 parameters vs bench/calibrate.py, ${bad.length} mismatches`); if(bad.length) process.exit(1);
