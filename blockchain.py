from web3 import Web3
import json

def load_web3():
    web3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))  # Ganache
    if not web3.is_connected():
        raise Exception("❌ Not connected to Ganache!")
    return web3

def load_contract(web3):
    with open("EnergyMarketplace_abi.json") as f:
        abi = json.load(f)
    contract_address = "0x..."  # Put your deployed contract address here
    return web3.eth.contract(address=contract_address, abi=abi)
