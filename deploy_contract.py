from solcx import compile_standard, install_solc
from web3 import Web3
import json

# 1. Connect to Ganache
ganache_url = "http://127.0.0.1:7545"
web3 = Web3(Web3.HTTPProvider(ganache_url))
chain_id = 1337
my_address = web3.eth.accounts[0]
private_key = "0x342d4aa16adb96f915dc9dd1c82582677df9bd9c2413a05a333250cbd10288d6"

# 2. Load & compile contract
with open("EnergyMarketplace.sol", "r") as file:
    source_code = file.read()

install_solc("0.8.0")
compiled = compile_standard({
    "language": "Solidity",
    "sources": {"EnergyMarketplace.sol": {"content": source_code}},
    "settings": {"outputSelection": {"*": {"*": ["abi", "evm.bytecode"]}}}
}, solc_version="0.8.0")

abi = compiled['contracts']['EnergyMarketplace.sol']['EnergyMarketplace']['abi']
bytecode = compiled['contracts']['EnergyMarketplace.sol']['EnergyMarketplace']['evm']['bytecode']['object']

# 3. Deploy contract
contract = web3.eth.contract(abi=abi, bytecode=bytecode)
nonce = web3.eth.get_transaction_count(my_address)

tx = contract.constructor().build_transaction({
    'from': my_address,
    'nonce': nonce,
    'gas': 2000000,
    'gasPrice': web3.to_wei('20', 'gwei')
})

signed_tx = web3.eth.account.sign_transaction(tx, private_key=private_key)
tx_hash = web3.eth.send_raw_transaction(signed_tx.raw_transaction)

tx_receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

print("✅ Contract deployed at:", tx_receipt.contractAddress)

# Save ABI and contract address
with open("EnergyMarketplace_abi.json", "w") as f:
    json.dump(abi, f)

with open("contract_address.txt", "w") as f:
    f.write(tx_receipt.contractAddress)
