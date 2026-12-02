import copy
import json
from pathlib import Path
import unittest

from decision_v3 import GATES, actual_fields, validate_context, validate_draft, validate_review, validate_topic
from v3_fixtures import context, populate, script_for


class DecisionV3Tests(unittest.TestCase):
    def setUp(self):
        self.source = {"asset_id": "SRC", "source_sha256": "1" * 64, "locator": "line 1", "read": True}
        self.brief = {"source_inventory": {"checked_assets": [self.source]}}
        self.topic = populate({"id": "01", "platform": "xiaohongshu", "audience": "Sample buyer",
                               "buyer_decision": "Can I approve the print sample?",
                               "payoff": "A way to check whether the print fits",
                               "next_step": "Compare at full scale",
                               "copy": {"cover_main": "Can you approve this nursery print?",
                                        "cover_sub": "Check scale against a cut line",
                                        "hook": "The proof on a phone hides the cut line.",
                                        "suspense": "Put the full-scale sample over the pattern template.",
                                        "body": "Check where the motif meets the cut line on two samples.",
                                        "calling": "Compare at full scale before you approve.",
                                        "comment": "Which edge of your pattern needs a check?"}}, self.source)
        self.d = self.topic["decision_v3"]
        self.script = script_for(self.topic)
        self.batch = {"scripts": [self.script]}
        self.selected = {"01": self.topic}
        fields = actual_fields(self.script, self.topic)
        self.review = {"batch_sha256": "sha", "reviewer_id": "reader",
                       "scripts": [{"plan_id": "01",
                                    "fields": [{"id": f, "quote": t, "status": "PASS", "reason": "Fixture"}
                                               for f, t in fields.items()],
                                    "gates": [{"id": g, "fields": list(f), "status": "PASS", "reason": "Fixture"}
                                              for g, f in GATES.items()]}]}

    def test_t01_duplicate_angles_are_rejected(self):
        alt = self.d["entries"][1]
        alt.update({k: v for k, v in self.d["entries"][0].items() if k != "id"})
        with self.assertRaisesRegex(ValueError, "ENTRIES_NOT_DISTINCT"):
            validate_topic(self.topic, self.brief)

    def test_t02_information_cannot_claim_comparison(self):
        self.d["claims"][0]["type"] = "comparison"
        with self.assertRaisesRegex(ValueError, "CLAIM_OVERREACH"):
            validate_topic(self.topic, self.brief)

    def test_t03_draft_body_without_the_promised_proof_fails(self):
        self.script["segments"][2]["text"] = "The service looks wonderful."
        with self.assertRaisesRegex(ValueError, "CLAIM_QUOTE_MISMATCH"):
            validate_draft(self.batch, self.selected)

    def test_t04_benefit_cannot_repeat_feature(self):
        self.d["value_map"]["feature"] = self.topic["payoff"]
        with self.assertRaisesRegex(ValueError, "BENEFIT_MAP_INVALID"):
            validate_topic(self.topic, self.brief)

    def test_t05_calling_or_comment_failure_is_noncompensable(self):
        self.review["scripts"][0]["fields"][-1]["status"] = "FAIL"
        with self.assertRaisesRegex(ValueError, "NINE_FIELD_BLOCKED"):
            validate_review(self.batch, self.selected, self.review, "sha", "reader")

    def test_t06_stale_offer_and_noncomparable_benchmark_fail(self):
        evidence = self.d["evidence"][0]
        evidence["valid_until"] = "2026-11-26"
        with self.assertRaisesRegex(ValueError, "EVIDENCE_STALE"):
            validate_topic(self.topic, self.brief)
        evidence.pop("valid_until")
        evidence.update(status="VERIFIED", kind="comparison")
        self.d["purchase"].update(status="ADVANTAGE_VERIFIED",
                                  comparison={k: "mismatched" for k in (
                                      "option", "alternative", "dimension", "scenario", "period",
                                      "specification", "denominator")})
        with self.assertRaisesRegex(ValueError, "COMPARISON_NOT_COMPARABLE"):
            validate_topic(self.topic, self.brief)

    def test_t07_handoff_drift_is_rejected(self):
        self.script["v3_content_entry"] = "Spot clipping after cutting"
        with self.assertRaisesRegex(ValueError, "HANDOFF_DRIFT"):
            validate_draft(self.batch, self.selected)

    def test_t08_basic_fact_information_path_and_review(self):
        self.assertEqual(validate_topic(self.topic, self.brief)["purchase"]["status"], "INFO_ONLY")
        validate_draft(self.batch, self.selected)
        validate_review(self.batch, self.selected, self.review, "sha", "reader")

    def test_t09_customer_testimonial_stays_within_sample(self):
        self.d["evidence"][0]["kind"] = "experience"
        self.d["claims"][0]["population"] = "all_buyers"
        with self.assertRaisesRegex(ValueError, "TESTIMONIAL_OVERREACH"):
            validate_topic(self.topic, self.brief)

    def test_t10_proven_service_is_not_a_guaranteed_business_outcome(self):
        self.d["evidence"][0]["kind"] = "service"
        self.d["claims"][0]["guaranteed_outcome"] = True
        with self.assertRaisesRegex(ValueError, "CLAIM_OVERREACH"):
            validate_topic(self.topic, self.brief)

    def test_editorial_gate_is_separate_from_nine_field_passes(self):
        candidate = copy.deepcopy(self.review)
        candidate["scripts"][0]["gates"][-1]["status"] = "NOT_RUN"
        with self.assertRaisesRegex(ValueError, "THREE_GATE_BLOCKED"):
            validate_review(self.batch, self.selected, candidate, "sha", "reader")

    def test_visible_cover_rejects_unfounded_advantage_even_when_ledger_is_safe(self):
        self.topic["copy"]["cover_main"] = "全城最值的温泉，周六夜场每人79元"
        with self.assertRaisesRegex(ValueError, "VISIBLE_COPY_OVERREACH"):
            validate_topic(self.topic, self.brief)

    def test_visible_copy_and_false_claim_cannot_relabel_unsupported_price_as_fact(self):
        self.d["claims"][0]["text"] = "周六夜场每人79元"
        with self.assertRaisesRegex(ValueError, "VISIBLE_COPY_UNSUPPORTED_METRIC"):
            validate_topic(self.topic, self.brief)
        self.d["claims"][0]["text"] = self.topic["copy"]["body"]
        self.script["segments"][2]["text"] = "汤池夜场开到凌晨"
        with self.assertRaisesRegex(ValueError, "VISIBLE_COPY_UNSUPPORTED_AVAILABILITY"):
            validate_draft(self.batch, self.selected, self.brief)

    def test_calibrated_topic_requires_a_separate_buying_question(self):
        context = {"expression_calibration": 1}
        with self.assertRaisesRegex(ValueError, "CONTRACT_INVALID"):
            validate_topic(self.topic, self.brief, context)
        self.d["expression_calibration"] = {
            "topic": self.topic["copy"]["cover_main"],
            "evidence_boundary": "Illustration proof only",
        }
        with self.assertRaisesRegex(ValueError, "TOPIC_IS_COVER_COPY"):
            validate_topic(self.topic, self.brief, context)
        self.d["expression_calibration"]["topic"] = "How to use the cut line before sample approval?"
        validate_topic(self.topic, self.brief, context)

    def test_calibrated_review_requires_actual_body_evidence_and_bridge_delta(self):
        topic = "Inspect the cut line before sample approval"
        self.d["expression_calibration"] = {"topic": topic, "evidence_boundary": "Illustration proof only"}
        script = script_for(self.topic)
        self.batch["scripts"] = [script]
        audit = self.review["scripts"][0]
        with self.assertRaisesRegex(ValueError, "CONTRACT_INVALID"):
            validate_review(self.batch, self.selected, self.review, "sha", "reader")
        calibration = audit["expression_calibration"] = {
            "topic": topic, "bridge_delta": self.topic["copy"]["suspense"],
            "body_answer": self.topic["copy"]["body"], "body_claim_id": "C01",
            "calling_exchange": "The buyer gets a way to compare the full sample before approval",
            "comment_variable": "The edge that needs checking",
        }
        with self.assertRaisesRegex(ValueError, "BRIDGE_DELTA_NOT_EXPLAINED"):
            validate_review(self.batch, self.selected, self.review, "sha", "reader")
        calibration["bridge_delta"] = "The buyer can use a full-scale overlay to find clipping."
        calibration["body_claim_id"] = "C99"
        with self.assertRaisesRegex(ValueError, "BODY_ANSWER_UNGROUNDED"):
            validate_review(self.batch, self.selected, self.review, "sha", "reader")
        calibration["body_claim_id"] = "C01"
        validate_review(self.batch, self.selected, self.review, "sha", "reader")

        self.d["expression_calibration"]["information_card_refs"] = ["CARD1"]
        calibration.update(information_card_refs=["CARD1"], card_alignment="The same pre-approval decision",
                           calling_reward_quote="Get a scale-check suggestion.")
        script["segments"][-1]["text"] += " Get a scale-check suggestion."
        validate_review(self.batch, self.selected, self.review, "sha", "reader", 2)

        script["segments"].insert(-1, {"role": "value", "text": "We also made a dark version."})
        previous_answer = calibration["body_answer"]
        calibration["body_answer"] = "We also made a dark version."
        with self.assertRaisesRegex(ValueError, "BODY_ANSWER_PROOF_DISCONNECTED"):
            validate_review(self.batch, self.selected, self.review, "sha", "reader", 2)
        calibration["body_answer"] = previous_answer
        calibration["information_card_refs"] = []
        with self.assertRaisesRegex(ValueError, "INFORMATION_CARD_REVIEW_DRIFT"):
            validate_review(self.batch, self.selected, self.review, "sha", "reader", 2)
        calibration["information_card_refs"] = ["CARD1"]
        calibration["calling_reward_quote"] = self.d["calling_action"]
        with self.assertRaisesRegex(ValueError, "CALLING_REWARD_UNGROUNDED"):
            validate_review(self.batch, self.selected, self.review, "sha", "reader", 2)

    def test_provided_card_must_be_selected_from_read_intake_sources(self):
        context = {"expression_calibration": 2, "information_card_source_ids": ["CARD1"]}
        self.d["expression_calibration"] = {"topic": "Inspect the cut line before sample approval",
                                            "evidence_boundary": "Illustration proof only",
                                            "information_card_refs": ["CARD1"]}
        with self.assertRaisesRegex(ValueError, "INFORMATION_CARD_SOURCE_MISMATCH"):
            validate_topic(self.topic, self.brief, context)
        self.brief["source_inventory"]["checked_assets"].append({"asset_id": "CARD1", "read": True})
        validate_topic(self.topic, self.brief, context)

    def test_verified_intake_requires_the_fixed_snapshot_and_relevant_guidance(self):
        config = Path(__file__).resolve().parents[1] / "assets/connection-config.json"
        pin = json.loads(config.read_text(encoding="utf-8"))["private_knowledge"]
        ids = ("buyer-expression-card-review", "illustration-v4-buyer-decision")
        entries = [{"id": name, "locator": "line 1", "use": "regression",
                    "citation": f"https://github.com/{pin['repository']}/blob/{pin['asset_ref']}/{name}"}
                   for name in ids]
        snapshot = {**pin, "status": "VERIFIED", "assets": entries}
        request = {**context("commercial-illustration"), "expression_calibration": 2, "knowledge": snapshot}
        validate_context(request)
        with self.assertRaisesRegex(ValueError, "KB_VERSION_MISMATCH"):
            validate_context({**request, "knowledge": {**snapshot, "registry_ref": "0" * 40}})
        with self.assertRaisesRegex(ValueError, "KB_CALIBRATION_MISSING"):
            validate_context({**request, "knowledge": {**snapshot, "assets": entries[:1]}})
