import asyncio
import copy
import unittest
from unittest.mock import patch

import main
import seed_data
from fastapi import HTTPException
from models import ChatRequest, MemoryEditRequest, MemoryPinRequest, ReplyComparisonRequest


class DemoMemoryFeatureTests(unittest.TestCase):
    def setUp(self):
        self.original_memories = copy.deepcopy(main._demo_memories)
        self.original_history = copy.deepcopy(main._session_history)
        self.original_curation = copy.deepcopy(main._memory_curation)
        main._demo_memories = {customer.id: [] for customer in main._customers}
        main._session_history = {}
        main._memory_curation = {}
        self.patches = [
            patch.object(main, "_hindsight_configured", return_value=False),
            patch.object(main, "_save_demo_memories"),
            patch.object(main, "_save_memory_curation"),
            patch.object(
                main,
                "_generate_reply",
                side_effect=lambda *reply_args: main._demo_reply(*reply_args[:3]),
            ),
        ]
        for active_patch in self.patches:
            active_patch.start()

    def tearDown(self):
        for active_patch in reversed(self.patches):
            active_patch.stop()
        main._demo_memories = self.original_memories
        main._session_history = self.original_history
        main._memory_curation = self.original_curation

    def test_seeded_memories_include_ticket_provenance_and_can_be_curated(self):
        ticket = seed_data.PAST_TICKETS["maria-chen"][0]
        provenance = seed_data.ticket_provenance(ticket)
        memory_id = "demo-test-ticket"
        main._demo_memories["maria-chen"] = [
            {
                "id": memory_id,
                "text": ticket,
                "type": "experience",
                **provenance,
                "pinned": False,
            }
        ]

        listing = asyncio.run(main.get_memories("maria-chen"))
        memory = listing.memories[0]
        self.assertEqual(memory.source, "Ticket #4821")
        self.assertEqual(memory.date, "6 weeks ago")

        asyncio.run(main.pin_memory("maria-chen", memory_id, MemoryPinRequest(pinned=True)))
        self.assertTrue(asyncio.run(main.get_memories("maria-chen")).memories[0].pinned)

        asyncio.run(main.edit_memory("maria-chen", memory_id, MemoryEditRequest(text="Corrected support note.")))
        edited = asyncio.run(main.get_memories("maria-chen")).memories[0]
        self.assertEqual(edited.text, "Corrected support note.")
        self.assertTrue(edited.pinned)

        asyncio.run(main.forget_memory("maria-chen", memory_id))
        self.assertEqual(asyncio.run(main.get_memories("maria-chen")).memories, [])

    def test_customer_memory_ids_cannot_be_used_in_another_account(self):
        asyncio.run(main.chat(ChatRequest(customer_id="maria-chen", message="My export is slow.")))
        maria_memory = asyncio.run(main.get_memories("maria-chen")).memories[0]
        self.assertEqual(asyncio.run(main.get_memories("devon-wright")).memories, [])

        with self.assertRaises(HTTPException) as error:
            asyncio.run(
                main.edit_memory(
                    "devon-wright",
                    maria_memory.id,
                    MemoryEditRequest(text="Cross-account edit"),
                )
            )
        self.assertEqual(error.exception.status_code, 404)

        with self.assertRaises(HTTPException) as error:
            asyncio.run(main.forget_memory("devon-wright", maria_memory.id))
        self.assertEqual(error.exception.status_code, 404)
        self.assertEqual(len(asyncio.run(main.get_memories("maria-chen")).memories), 1)

    def test_comparison_is_read_only_and_uses_the_same_customer_context(self):
        ticket = seed_data.PAST_TICKETS["maria-chen"][0]
        main._demo_memories["maria-chen"] = [
            {
                "id": "demo-export-ticket",
                "text": ticket,
                "type": "experience",
                **seed_data.ticket_provenance(ticket),
            }
        ]
        memories_before = copy.deepcopy(main._demo_memories)
        history_before = copy.deepcopy(main._session_history)

        comparison = asyncio.run(
            main.compare_replies(
                ReplyComparisonRequest(
                    customer_id="maria-chen",
                    message="The export is still slow.",
                )
            )
        )

        self.assertNotEqual(comparison.with_memory, comparison.without_memory)
        self.assertEqual(comparison.recalled_memories[0].source, "Ticket #4821")
        self.assertEqual(main._demo_memories, memories_before)
        self.assertEqual(main._session_history, history_before)


if __name__ == "__main__":
    unittest.main()
