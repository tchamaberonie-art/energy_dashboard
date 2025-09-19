import streamlit as st
from web3 import Web3
import json

# ------------------------------
# Config
# ------------------------------
GANACHE_URL = "http://127.0.0.1:7545"
CONTRACT_ADDRESS = "0xCdc86aa7E79845C87Ee2FD5b3B7535Bb0c65BeCd"  # your contract
ABI_FILE = "EnergyMarketplace_abi.json"
ENERGY_FILE = "exported_energy_data.json"

# Accounts (Ganache)
PROSUMER = "0xd1C664f02bc4be3929855576c8De1128AE265A96"
CONSUMER = "0x9a1c0BCa76F5E6E801704500Cb1a1994a61647BF"
CONSUMER_PRIVATE_KEY = "0x49fcaea2eead2cee2ac078f750016f5cc336e3457e89d5cb490671e7e2035acf"  # get from Ganache key icon

# ------------------------------
# Setup
# ------------------------------
web3 = Web3(Web3.HTTPProvider(GANACHE_URL))
if not web3.is_connected():
    st.error("❌ Web3 not connected to Ganache!")
    st.stop()

with open(ABI_FILE) as f:
    abi = json.load(f)

contract = web3.eth.contract(address=CONTRACT_ADDRESS, abi=abi)

# ------------------------------
# Load exported energy
# ------------------------------
with open(ENERGY_FILE) as f:
    energy_data = json.load(f)

export_mwh = energy_data.get("export_mwh", 0)
available_tokens = int(export_mwh * 1000)  # 1 token = 1 kWh

# ------------------------------
# UI
# ------------------------------
st.title("🔋 Decentralized Energy Marketplace")

st.text_input("🔗 Enter Contract Address:", CONTRACT_ADDRESS)

st.write(f"🌞 **Available Energy to Sell:** {export_mwh:.2f} MWh = {available_tokens} tokens")

st.subheader("🔌 Prosumer (Seller)")
st.write(PROSUMER)

st.subheader("💡 Consumer (Buyer)")
st.write(CONSUMER)

price = st.number_input("💸 Set Price (ZAR / token)", value=1.71, step=0.01)

tokens_to_buy = st.number_input("⚡ Tokens to Buy", min_value=1, step=1)

# Display balances
try:
    seller_balance = contract.functions.energyBalance(PROSUMER).call()
    buyer_balance = contract.functions.energyBalance(CONSUMER).call()
except Exception as e:
    seller_balance, buyer_balance = 0, 0
    st.error(f"⚠️ Could not fetch balances: {e}")

st.write(f"📊 Prosumer Token Balance: {seller_balance}")
st.write(f"📈 Consumer Token Balance: {buyer_balance}")

# ------------------------------
# Transaction Button
# ------------------------------
if st.button("⚡ Execute Transaction"):
    try:
        # Build transaction
        txn = contract.functions.buyEnergy(PROSUMER, tokens_to_buy).build_transaction({
            'from': CONSUMER,
            'nonce': web3.eth.get_transaction_count(CONSUMER),
            'gas': 2000000,
            'gasPrice': web3.to_wei('20', 'gwei')
        })

        # Sign and send
        signed = web3.eth.account.sign_transaction(txn, private_key=CONSUMER_PRIVATE_KEY)
        tx_hash = web3.eth.send_raw_transaction(signed.raw_transaction)
        receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

        st.success(f"✅ Transaction confirmed in block {receipt.blockNumber}")
        st.write(f"🔗 TX Hash: {tx_hash.hex()}")

        # Refresh balances
        seller_balance = contract.functions.energyBalance(PROSUMER).call()
        buyer_balance = contract.functions.energyBalance(CONSUMER).call()
        st.write(f"📊 Updated Prosumer Balance: {seller_balance}")
        st.write(f"📈 Updated Consumer Balance: {buyer_balance}")

        # Payment in ZAR
        cost = tokens_to_buy * price
        st.write(f"💰 Consumer paid: {cost:.2f} ZAR")

    except Exception as e:
        st.error(f"❌ Transaction failed: {e}")
