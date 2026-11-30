// SPDX-License-Identifier: MIT
pragma solidity ^0.8.30;

/// Local prototype: one issuer, immutable document/version commitments.
contract EvidenceRegistry {
    address public immutable issuer;
    struct Commitment { bytes32 digest; uint256 blockNumber; }
    mapping(bytes32 => Commitment) public commitments;
    event Anchored(bytes32 indexed key, bytes32 digest, string documentId, uint256 version);

    constructor() { issuer = msg.sender; }

    function anchor(string calldata documentId, uint256 version, bytes32 digest) external {
        require(msg.sender == issuer, "unauthorized issuer");
        require(bytes(documentId).length > 0 && version > 0 && digest != bytes32(0), "invalid manifest");
        bytes32 key = keccak256(abi.encode(documentId, version));
        require(commitments[key].blockNumber == 0, "version already anchored");
        commitments[key] = Commitment(digest, block.number);
        emit Anchored(key, digest, documentId, version);
    }
}
