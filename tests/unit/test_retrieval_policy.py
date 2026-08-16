import unittest

from urban_renewal_agent.application.retrieval_policy import (
    reciprocal_rank_fusion,
    select_retrieval_mode,
)
from urban_renewal_agent.domain.models import QueryKind, RankedCandidate, RetrievalMode


class RetrievalPolicyTests(unittest.TestCase):
    def test_fundamental_question_uses_knowledge_cards(self) -> None:
        mode = select_retrieval_mode(
            query_kind=QueryKind.FUNDAMENTAL, vector_index_available=True
        )
        self.assertEqual(mode, RetrievalMode.KNOWLEDGE_CARD)

    def test_document_question_degrades_when_vector_index_is_empty(self) -> None:
        mode = select_retrieval_mode(query_kind=QueryKind.DOCUMENT, vector_index_available=False)
        self.assertEqual(mode, RetrievalMode.KEYWORD_ONLY)

    def test_rrf_rewards_candidates_supported_by_two_channels(self) -> None:
        fused = reciprocal_rank_fusion(
            [
                [
                    RankedCandidate(identifier="chunk-a", source="keyword", rank=1),
                    RankedCandidate(identifier="chunk-b", source="keyword", rank=2),
                ],
                [RankedCandidate(identifier="chunk-b", source="vector", rank=1)],
            ]
        )
        self.assertEqual(fused[0].identifier, "chunk-b")
        self.assertEqual(fused[0].sources, ("keyword", "vector"))

    def test_rrf_rejects_invalid_rank(self) -> None:
        with self.assertRaises(ValueError):
            reciprocal_rank_fusion([[RankedCandidate(identifier="x", source="keyword", rank=0)]])


if __name__ == "__main__":
    unittest.main()
