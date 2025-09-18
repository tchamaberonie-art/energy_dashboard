import streamlit as st
from web3 import Web3
import json

st.title("🔋 Decentralized Energy Marketplace")

# ------------------------
# Connect to Ganache
# ------------------------
ganache_url = "http://127.0.0.1:7545"
web3 = Web3(Web3.HTTPProvider(ganache_url))

if not web3.is_connected():
    st.error("❌ Cannot connect to Ganache!")
    st.stop()

# ------------------------
# Load ABI and Contract
# ------------------------
with open("EnergyMarketplace_abi.json") as f:
    abi = json.load(f)

contract_address = st.text_input("🔗 Enter Contract Address:", "0xYourContractAddressHere")

if contract_address:
    try:
        contract = web3.eth.contract(address=contract_address, abi=abi)
    except:
        st.error("⚠️ Invalid contract address or ABI.")
        st.stop()

# ------------------------
# Load Energy Data
# ------------------------
with open("exported_energy_data.json") as f:
    energy_data = json.load(f)

exported_mwh = energy_data.get("export_mwh", 0)
tokens_available = int(exported_mwh * 1000)  # 1 token = 1 kWh

st.success(f"🌞 Available Energy to Sell: `{exported_mwh} MWh` = `{tokens_available} tokens`")

# ------------------------
# Choose Accounts
# ------------------------
accounts = web3.eth.accounts
prosumer = st.selectbox("🔌 Prosumer (Seller)", accounts)
consumer = st.selectbox("💡 Consumer (Buyer)", accounts[::-1])

# ------------------------
# Set Energy Price (ZAR per token)
# ------------------------
price_per_token = st.number_input("💸 Set Price (ZAR / token)", value=2.25, step=0.01)

# ------------------------
# Buy Energy
# ------------------------
tokens_to_buy = st.slider("⚡ Tokens to Buy", min_value=100, max_value=tokens_available, step=100)

if st.button("🛒 Buy Energy"):
    try:
        # Estimate gas
        txn = contract.functions.buyEnergy(prosumer, tokens_to_buy).build_transaction({
            'from': consumer,
            'nonce': web3.eth.get_transaction_count(consumer),
            'gas': 2000000,
            'gasPrice': web3.to_wei('20', 'gwei')
        })

        # Since Ganache is local, we can sign with a private key
        # You can load keys securely instead of hardcoding
        private_key = st.text_input("🔑 Enter Private Key of Consumer", type="password")

        if private_key:
            signed_txn = web3.eth.account.sign_transaction(txn, private_key=private_key)
            tx_hash = web3.eth.send_raw_transaction(signed_txn.raw_transaction)
            receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
            st.success(f"✅ Transaction Successful! Hash: {tx_hash.hex()}")
        else:
            st.warning("Please enter your private key to sign the transaction.")

    except Exception as e:
        st.error(f"❌ Error: {str(e)}")

# ------------------------
# Display Balances
# ------------------------
if contract_address:
    try:
        balance_prosumer = contract.functions.energyBalance(prosumer).call()
        balance_consumer = contract.functions.energyBalance(consumer).call()
        st.info(f"📊 Prosumer Token Balance: `{balance_prosumer}`")
        st.info(f"📈 Consumer Token Balance: `{balance_consumer}`")
    except:
        st.warning("⚠️ Could not retrieve balances. Make sure the contract is correct.")
