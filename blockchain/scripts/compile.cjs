const fs = require('node:fs');
const path = require('node:path');
const solc = require('solc');
const root = path.join(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'contracts/EvidenceRegistry.sol'), 'utf8');
const output = JSON.parse(solc.compile(JSON.stringify({language:'Solidity',sources:{'EvidenceRegistry.sol':{content:source}},settings:{evmVersion:'shanghai',optimizer:{enabled:true,runs:200},outputSelection:{'*':{'*':['abi','evm.bytecode.object','evm.deployedBytecode.object']}}}})));
for (const error of output.errors || []) {
  console.error(error.formattedMessage);
  if (error.severity === 'error') process.exitCode = 1;
}
if (!process.exitCode) {
  const c = output.contracts['EvidenceRegistry.sol'].EvidenceRegistry;
  fs.mkdirSync(path.join(root,'artifacts'),{recursive:true});
  fs.writeFileSync(path.join(root,'artifacts/EvidenceRegistry.json'),JSON.stringify({compiler:solc.version(),abi:c.abi,bytecode:'0x'+c.evm.bytecode.object,runtime:'0x'+c.evm.deployedBytecode.object},null,2)+'\n');
}
