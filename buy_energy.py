from web3 import Web3
import json

web3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))

buyer = web3.eth.accounts[1]  # second account
seller = web3.eth.accounts[0]
private_key = "0x168b5703b85cb2ff638cb1b17cf2d830a20020e39c9f720d8db8699de15f9c59"

# Load contract
with open("EnergyMarketplace_abi.json") as f:
    abi = json.load(f)

with open("contract_address.txt") as f:
    contract_address = f.read().strip()

contract = web3.eth.contract(address=contract_address, abi=abi)

# Buy tokens
amount = 1000

print(f"🔄 Buying {amount} tokens from {seller}")

txn = contract.functions.buyEnergy(seller, amount).build_transaction({
    'from': buyer,
    'nonce': web3.eth.get_transaction_count(buyer),
    'gas': 2000000,
    'gasPrice': web3.to_wei('20', 'gwei')
})

signed = web3.eth.account.sign_transaction(txn, private_key=private_key)
tx_hash = web3.eth.send_raw_transaction(signed.raw_transaction)

receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

print("✅ Purchase complete! TX:", tx_hash.hex())
