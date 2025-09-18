from web3 import Web3
import json

# Connect to Ganache
web3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))
account = web3.eth.accounts[0]
private_key = "0x342d4aa16adb96f915dc9dd1c82582677df9bd9c2413a05a333250cbd10288d6"

# Load contract
with open("EnergyMarketplace_abi.json") as f:
    abi = json.load(f)

with open("contract_address.txt") as f:
    contract_address = f.read().strip()

contract = web3.eth.contract(address=contract_address, abi=abi)

# Load energy data
with open("exported_energy_data.json") as f:
    data = json.load(f)

export_mwh = data["export_mwh"]
tokens = int(export_mwh * 1000)

print(f"🌞 Selling {tokens} energy tokens...")

# Build transaction
txn = contract.functions.sellEnergy(tokens).build_transaction({
    'from': account,
    'nonce': web3.eth.get_transaction_count(account),
    'gas': 2000000,
    'gasPrice': web3.to_wei('20', 'gwei')
})

signed_txn = web3.eth.account.sign_transaction(txn, private_key=private_key)
tx_hash = web3.eth.send_raw_transaction(signed_txn.raw_transaction)

receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

print("✅ Tokens sold! TX Hash:", tx_hash.hex())
