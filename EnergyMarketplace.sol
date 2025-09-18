// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract EnergyMarketplace {
    address public owner;

    mapping(address => uint256) public energyBalance;

    event EnergySold(address indexed seller, uint256 amount);
    event EnergyBought(address indexed buyer, uint256 amount);

    constructor() {
        owner = msg.sender;
    }

    function sellEnergy(uint256 amount) public {
        energyBalance[msg.sender] += amount;
        emit EnergySold(msg.sender, amount);
    }

    function buyEnergy(address seller, uint256 amount) public {
        require(energyBalance[seller] >= amount, "Insufficient energy");
        energyBalance[seller] -= amount;
        energyBalance[msg.sender] += amount;
        emit EnergyBought(msg.sender, amount);
    }

    function getMyEnergyBalance() public view returns (uint256) {
        return energyBalance[msg.sender];
    }
}
