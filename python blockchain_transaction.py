from web3 import Web3
import json

# ------------------------------
# Connect to Ganache
# ------------------------------
ganache_url = "http://127.0.0.1:7545"
web3 = Web3(Web3.HTTPProvider(ganache_url))
account = web3.eth.accounts[0]  # First account from Ganache

if not web3.is_connected():
    raise Exception("❌ Web3 is not connected to Ganache!")

# ------------------------------
# Load contract
# ------------------------------
with open("EnergyMarketplace_abi.json") as f:
    abi = json.load(f)

contract_address = "0x7EF2e0048f5bAeDe046f6BF797943daF4ED8CB47"
contract = web3.eth.contract(address=contract_address, abi=abi)

# ------------------------------
# Load exported energy
# ------------------------------
with open("exported_energy_data.json") as f:
    data = json.load(f)

export_mwh = data["export_mwh"]
tokens_to_send = int(export_mwh * 1000)

print(f"🌞 Exported Energy: {export_mwh} MWh = {tokens_to_send} tokens")

# ------------------------------
# Build transaction
# ------------------------------
sender_address = web3.eth.accounts[0]
private_key = "0xb8e081d13b6c69fda4d6ec21d78fe65d98bf27073418d63d9f77e2b0be7f0dc8"

txn = contract.functions.sellEnergy(tokens_to_send).build_transaction({
    'from': sender_address,
    'nonce': web3.eth.get_transaction_count(sender_address),
    'gas': 2000000,
    'gasPrice': web3.to_wei('20', 'gwei')
})

signed_txn = web3.eth.account.sign_transaction(txn, private_key=private_key)
tx_hash = web3.eth.send_raw_transaction(signed_txn.raw_transaction)

print(f"🚀 Transaction sent! TX Hash: {tx_hash.hex()}")
tx_receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
print(f"✅ Transaction confirmed in block: {tx_receipt.blockNumber}")

# ------------------------------
# ✅ Check balance properly
# ------------------------------
balance = contract.functions.getMyEnergyBalance().call()
# Or use this if `energyBalance` is public:
# balance = contract.functions.energyBalance(account).call()

print(f"🔋 Energy Token Balance: {balance} tokens")
