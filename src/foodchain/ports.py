"""Provider boundaries for integrations that are not configured yet."""

from typing import Protocol

from foodchain.domain import AnchorReceipt, AnchorRequest, GeneratedAnswer, RetrievalResponse


class AnswerProvider(Protocol):
    async def generate(self, evidence_packet: RetrievalResponse) -> GeneratedAnswer:
        """Generate only from a bounded packet; no database/query access is exposed."""


class AnchorProvider(Protocol):
    async def anchor(self, request: AnchorRequest) -> AnchorReceipt:
        """Submit a document manifest digest and return a chain receipt."""

    async def verify(self, request: AnchorRequest, receipt: AnchorReceipt) -> AnchorReceipt:
        """Read the chain and compare the stored digest with the expected manifest."""
