import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hermes_bcc.matter import matter_store

from hermes_bcc.delivery import delivery_guard, register_delivery_guard


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def valid_args():
    fixture = json.loads(
        (PROJECT_ROOT / "fixtures" / "uc2" / "pipeline.json").read_text(encoding="utf-8")
    )
    stages = {stage["id"]: stage["payload"] for stage in fixture["stages"]}
    deliverable = copy.deepcopy(stages["deliverable"])
    deliverable["conflict_of_laws"] = copy.deepcopy(stages["conflict"])
    deliverable["sources"] = [
        copy.deepcopy(stages[stage_id])
        for stage_id in (
            "source-ldip",
            "source-rome-i",
            "source-lugano-jurisdiction",
            "source-lugano-enforcement",
        )
    ]
    return {
        "deliverable": deliverable,
        "findings": [copy.deepcopy(stages["finding-ch"]), copy.deepcopy(stages["finding-fr"])],
        "gatekeeper": copy.deepcopy(stages["gatekeeper"]),
        "citation": copy.deepcopy(stages["citation"]),
    }


class DeliveryTests(unittest.TestCase):
    def test_valid_uc2_delivery_preserves_gatekeeper_warnings(self):
        result = json.loads(delivery_guard(valid_args()))

        self.assertTrue(result["delivery_allowed"])
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"][0]["id"], "G1")
        self.assertIn("message_for_user", result["warnings"][0])
        self.assertIn("recommended_action", result["warnings"][0])

    def test_blocking_gatekeeper_flag_wins_even_if_report_allows_delivery(self):
        args = valid_args()
        args["gatekeeper"]["flags"][0]["severity"] = "block"
        args["gatekeeper"]["delivery_allowed"] = True

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("block" in error for error in result["errors"]))

    def test_mismatch_or_unverified_citations_block_delivery(self):
        for status in ("MISMATCH", "UNVERIFIED"):
            with self.subTest(status=status):
                args = valid_args()
                args["citation"]["results"][0]["status"] = status
                args["citation"]["delivery_allowed"] = True
                result = json.loads(delivery_guard(args))
                self.assertFalse(result["delivery_allowed"])

    def test_every_sourced_claim_requires_its_citation_result_pair(self):
        args = valid_args()
        args["citation"]["results"] = [
            result for result in args["citation"]["results"] if result["claim_ref"] != "C4"
        ]
        args["citation"]["summary"]["match"] = 3

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(
            any("C4" in error and "S-LUGANO-ENFORCEMENT" in error for error in result["errors"])
        )

    def test_citation_summary_must_match_results(self):
        args = valid_args()
        args["citation"]["summary"]["match"] = 3

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("summary" in error for error in result["errors"]))

    def test_tier_c_claims_require_gatekeeper_coverage(self):
        args = valid_args()
        args["findings"][0]["coverage_tier"] = "C"
        args["findings"][0]["tier_reason"] = "No case law supplied; test coverage downgrade."
        args["deliverable"]["jurisdiction_table"][0]["coverage_tier"] = "C"

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("C1" in error and "C4" not in error for error in result["errors"]))

        for claim_id in ("C1", "C4"):
            args["gatekeeper"]["flags"].append({
                "id": f"G-{claim_id}",
                "jurisdiction": "ch",
                "claim_ref": claim_id,
                "severity": "warn",
                "reason": "tier_c_claim",
                "message_for_user": "Consult local counsel.",
                "recommended_action": "Review the tier C claim with local counsel.",
            })
        result = json.loads(delivery_guard(args))
        self.assertTrue(result["delivery_allowed"])

    def test_deliverable_tiers_match_every_finding(self):
        args = valid_args()
        args["deliverable"]["jurisdiction_table"][0]["coverage_tier"] = "A"

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("ch" in error and "A" in error and "B" in error for error in result["errors"]))

        args = valid_args()
        args["deliverable"]["jurisdiction_table"] = [
            row for row in args["deliverable"]["jurisdiction_table"] if row["code"] != "fr"
        ]
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("fr" in error and "missing" in error for error in result["errors"]))

    def test_legal_family_principle_forces_tier_c(self):
        args = valid_args()
        args["findings"][0]["claims"][0]["basis"] = "legal_family_principle"

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("tier C" in error for error in result["errors"]))

    def test_malformed_deliverable_fails_without_exception(self):
        args = valid_args()
        del args["deliverable"]["sources"]

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("schema" in error.lower() for error in result["errors"]))

    def test_unknown_practice_contract_fails_delivery(self):
        args = valid_args()
        args["practice"] = [{"contract": "SomethingElse"}]

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("Unknown practice contract" in error for error in result["errors"]))

    def test_delivery_guard_tool_registration_uses_handler(self):
        class Context:
            def register_tool(self, name, toolset, schema, handler, **kwargs):
                self.name = name
                self.handler = handler
                self.schema = schema

        context = Context()
        register_delivery_guard(context)
        self.assertEqual(context.name, "bcc_delivery_guard")
        self.assertEqual(
            context.schema["parameters"]["required"],
            ["deliverable", "findings", "gatekeeper", "citation"],
        )
        result = json.loads(context.handler(valid_args()))
        self.assertTrue(result["delivery_allowed"])


class DeliveryMatterGateTests(unittest.TestCase):
    def _matter_dir(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher = patch.dict(
            os.environ,
            {"BCC_MATTER_DIR": tmp.name, "BCC_ATTORNEYS": "responsible-attorney"},
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        return tmp.name

    def _open_matter(self, matter_id, parties, adverse, with_confirmed_conflict=False):
        matter_store({"operation": "open", "matter_id": matter_id, "run_id": "r"})
        if with_confirmed_conflict:
            matter_store({"operation": "open", "matter_id": "m-existing", "run_id": "r"})
            matter_store({
                "operation": "record", "matter_id": "m-existing", "run_id": "r",
                "section": "intake", "entry": {"parties": parties, "adverse_parties": []},
            })
            parties, adverse = ["NewClient AG"], parties
        matter_store({
            "operation": "record", "matter_id": matter_id, "run_id": "r",
            "section": "intake", "entry": {"parties": parties, "adverse_parties": adverse},
        })

    def test_sourced_practice_entries_require_citation_results(self):
        self._matter_dir()
        self._open_matter("m-1", ["Client AG"], ["Opponent Srl"])
        practice = [{
            "contract": "CorporateAnalysis", "version": "0.1",
            "run_id": "r", "agent": "corporate-expert", "created_at": "2026-12-15T12:00:00Z",
            "entity_and_form": [{"jurisdiction": "ch", "form": "Fixture",
                                 "capital": "uncertain", "governance": [], "source": "S-FIX-1"}],
            "transactions": [], "regulatory_filings": [],
            "open_issues": [], "confidence": 0.4, "sources": ["S-FIX-1"],
        }]
        args = valid_args()
        args["practice"] = practice
        args["matter_id"] = "m-1"

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("P:CorporateAnalysis:entity_and_form:1" in error for error in result["errors"]))

        args["citation"]["results"].append({
            "claim_ref": "P:CorporateAnalysis:entity_and_form:1", "source_ref": "S-FIX-1",
            "citation_as_written": "x", "citation_normalised": "x",
            "exists": "yes", "status": "MATCH", "note": "",
        })
        args["citation"]["summary"]["match"] += 1
        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision",
            "entry": {
                "deliverable_ref": args["deliverable"]["run_id"], "decision": "approved",
                "approved_by": "responsible-attorney", "approved_at": "2026-12-16T12:00:00Z",
            },
        })
        result = json.loads(delivery_guard(args))
        self.assertTrue(result["delivery_allowed"], result["errors"])

    def test_practice_without_matter_fails_delivery(self):
        args = valid_args()
        args["practice"] = [{
            "contract": "CorporateAnalysis", "version": "0.1",
            "run_id": "r", "agent": "corporate-expert", "created_at": "2026-12-15T12:00:00Z",
            "entity_and_form": [{"jurisdiction": "ch", "form": "Fixture",
                                 "capital": "uncertain", "governance": [], "source": "S-FIX-1"}],
            "transactions": [], "regulatory_filings": [],
            "open_issues": [], "confidence": 0.4, "sources": ["S-FIX-1"],
        }]
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("requires a recorded matter" in error for error in result["errors"]))

    def test_confirmed_conflict_matter_blocks_delivery(self):
        self._matter_dir()
        self._open_matter("m-1", ["ExampleCo Ltd"], [], with_confirmed_conflict=True)
        args = valid_args()
        args["matter_id"] = "m-1"
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("confirmed conflict" in error for error in result["errors"]))

    def test_potential_conflict_requires_supervision_approval(self):
        self._matter_dir()
        matter_store({"operation": "open", "matter_id": "m-existing", "run_id": "r"})
        matter_store({
            "operation": "record", "matter_id": "m-existing", "run_id": "r",
            "section": "intake", "entry": {"parties": ["Alpha Beta GmbH"], "adverse_parties": []},
        })
        matter_store({"operation": "open", "matter_id": "m-1", "run_id": "r"})
        recorded = json.loads(matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "intake",
            "entry": {"parties": ["NewClient AG"], "adverse_parties": ["Alpha Beta Gamma AG"]},
        }))
        self.assertEqual(recorded["matter"]["conflict_check"], "potential_conflict")

        args = valid_args()
        args["matter_id"] = "m-1"
        blocked = json.loads(delivery_guard(args))
        self.assertFalse(blocked["delivery_allowed"])
        self.assertTrue(any(
            "potential conflict" in error and "/intl-supervise" in error
            for error in blocked["errors"]
        ), blocked["errors"])

        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision",
            "entry": {
                "deliverable_ref": args["deliverable"]["run_id"], "decision": "approved",
                "approved_by": "responsible-attorney", "approved_at": "2026-12-20T12:00:00Z",
            },
        })
        allowed = json.loads(delivery_guard(args))
        self.assertTrue(allowed["delivery_allowed"], allowed["errors"])

    def test_missing_matter_fails_closed(self):
        self._matter_dir()
        args = valid_args()
        args["matter_id"] = "missing"
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("failed closed" in error for error in result["errors"]))

    def test_practice_deliverable_requires_supervision_approval(self):
        self._matter_dir()
        self._open_matter("m-1", ["Client AG"], ["Opponent Srl"])
        practice = [{
            "contract": "CorporateAnalysis", "version": "0.1",
            "run_id": "r", "agent": "corporate-expert", "created_at": "2026-12-15T12:00:00Z",
            "entity_and_form": [{"jurisdiction": "ch", "form": "Fixture",
                                 "capital": "uncertain", "governance": [], "source": "S-FIX-1"}],
            "transactions": [], "regulatory_filings": [],
            "open_issues": [], "confidence": 0.4, "sources": ["S-FIX-1"],
        }]
        args = valid_args()
        args["practice"] = practice
        args["citation"]["results"].append({
            "claim_ref": "P:CorporateAnalysis:entity_and_form:1", "source_ref": "S-FIX-1",
            "citation_as_written": "x", "citation_normalised": "x",
            "exists": "yes", "status": "MATCH", "note": "",
        })
        args["citation"]["summary"]["match"] += 1
        args["matter_id"] = "m-1"
        deliverable_ref = args["deliverable"]["run_id"]

        blocked = json.loads(delivery_guard(args))
        self.assertFalse(blocked["delivery_allowed"])
        self.assertTrue(any("/intl-supervise" in error for error in blocked["errors"]))

        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision",
            "entry": {
                "deliverable_ref": deliverable_ref, "decision": "approved",
                "approved_by": "responsible-attorney", "approved_at": "2026-12-16T12:00:00Z",
            },
        })
        allowed = json.loads(delivery_guard(args))
        self.assertTrue(allowed["delivery_allowed"], allowed["errors"])

    def test_pending_sign_off_reports_every_other_blocker_too(self):
        self._matter_dir()
        matter_store({"operation": "open", "matter_id": "m-existing", "run_id": "r"})
        matter_store({
            "operation": "record", "matter_id": "m-existing", "run_id": "r",
            "section": "intake", "entry": {"parties": ["Alpha Beta GmbH"], "adverse_parties": []},
        })
        self._open_matter("m-1", ["NewClient AG"], ["Alpha Beta Gamma AG"])
        args = valid_args()
        args["matter_id"] = "m-1"
        args["deliverable"]["jurisdiction_table"][0]["coverage_tier"] = "A"

        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("/intl-supervise" in error for error in result["errors"]))
        self.assertTrue(any("does not match finding tier" in error for error in result["errors"]), result["errors"])

    def test_supervision_approval_binds_to_the_deliverable_run_id(self):
        self._matter_dir()
        self._open_matter("m-1", ["Client AG"], ["Opponent Srl"])
        practice = [{
            "contract": "CorporateAnalysis", "version": "0.1",
            "run_id": "r", "agent": "corporate-expert", "created_at": "2026-12-15T12:00:00Z",
            "entity_and_form": [{"jurisdiction": "ch", "form": "Fixture",
                                 "capital": "uncertain", "governance": [], "source": "S-FIX-1"}],
            "transactions": [], "regulatory_filings": [],
            "open_issues": [], "confidence": 0.4, "sources": ["S-FIX-1"],
        }]
        args = valid_args()
        args["practice"] = practice
        args["citation"]["results"].append({
            "claim_ref": "P:CorporateAnalysis:entity_and_form:1", "source_ref": "S-FIX-1",
            "citation_as_written": "x", "citation_normalised": "x",
            "exists": "yes", "status": "MATCH", "note": "",
        })
        args["citation"]["summary"]["match"] += 1
        args["matter_id"] = "m-1"
        run_id = args["deliverable"]["run_id"]
        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision",
            "entry": {
                "deliverable_ref": run_id, "decision": "approved",
                "approved_by": "responsible-attorney", "approved_at": "2026-12-16T12:00:00Z",
            },
        })

        spoofed = json.loads(delivery_guard({**args, "deliverable_ref": "another-draft"}))
        self.assertFalse(spoofed["delivery_allowed"])
        self.assertTrue(any("does not match" in error for error in spoofed["errors"]))

        args.pop("deliverable_ref", None)
        allowed = json.loads(delivery_guard(args))
        self.assertTrue(allowed["delivery_allowed"], allowed["errors"])

    def test_rejected_supervision_blocks_and_absent_matter_id_keeps_old_behavior(self):
        self._matter_dir()
        self._open_matter("m-1", ["Client AG"], ["Opponent Srl"])
        args = valid_args()
        args["practice"] = [{
            "contract": "CorporateAnalysis", "version": "0.1",
            "run_id": "r", "agent": "corporate-expert", "created_at": "2026-12-15T12:00:00Z",
            "entity_and_form": [{"jurisdiction": "ch", "form": "Fixture",
                                 "capital": "uncertain", "governance": [], "source": "S-FIX-1"}],
            "transactions": [], "regulatory_filings": [],
            "open_issues": [], "confidence": 0.4, "sources": ["S-FIX-1"],
        }]
        args["citation"]["results"].append({
            "claim_ref": "P:CorporateAnalysis:entity_and_form:1", "source_ref": "S-FIX-1",
            "citation_as_written": "x", "citation_normalised": "x",
            "exists": "yes", "status": "MATCH", "note": "",
        })
        args["citation"]["summary"]["match"] += 1
        args["matter_id"] = "m-1"
        run_id = args["deliverable"]["run_id"]
        args["deliverable_ref"] = run_id
        matter_store({
            "operation": "record", "matter_id": "m-1", "run_id": "r",
            "section": "supervision",
            "entry": {
                "deliverable_ref": run_id, "decision": "rejected",
                "approved_by": "responsible-attorney", "approved_at": "2026-12-16T12:00:00Z",
            },
        })
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("/intl-supervise" in error for error in result["errors"]))

        no_matter = json.loads(delivery_guard(valid_args()))
        self.assertTrue(no_matter["delivery_allowed"])


class DocumentPlaceholderTests(unittest.TestCase):
    def _args_with_sections(self, sections, open_placeholders=None, source_ids=None):
        args = valid_args()
        args["deliverable"]["sections"] = sections
        args["deliverable"]["open_placeholders"] = open_placeholders or []
        if source_ids is not None:
            for source in args["deliverable"]["sources"]:
                source["id"] = source_ids[source["id"]]
        return args

    def _section_result(self, claim_ref, source_ref, heading, status="MATCH"):
        return {
            "claim_ref": claim_ref,
            "source_ref": source_ref,
            "citation_as_written": "art. 1",
            "citation_normalised": "Article 1",
            "exists": "yes",
            "status": status,
            "note": "",
            "section": heading,
        }

    def _with_section_results(self, args, results):
        args["citation"]["results"].extend(results)
        args["citation"]["summary"]["match"] += len(results)
        return args

    def test_source_placeholder_must_match_a_delivered_source_id(self):
        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "Law per {{source:S-ROM-I-4}} here."}]
        )
        self._with_section_results(args, [self._section_result("D1:1", "S-ROM-I-4", "S")])
        self.assertTrue(json.loads(delivery_guard(args))["delivery_allowed"])

        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "Law per {{source:S-NOPE-1}} here."}]
        )
        self._with_section_results(args, [self._section_result("D1:1", "S-NOPE-1", "S")])
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(
            any("S" in error and "S-NOPE-1" in error for error in result["errors"]), result["errors"]
        )

    def test_undeclared_factual_placeholder_blocks_and_declared_passes(self):
        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "Claim for [CLIENT_NAME] on [DATE_X]."}]
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("[CLIENT_NAME]" in error for error in result["errors"]))

        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "Claim for [CLIENT_NAME] on [DATE_X]."}],
            open_placeholders=["CLIENT_NAME", "DATE_X"],
        )
        self.assertTrue(json.loads(delivery_guard(args))["delivery_allowed"])

    def test_uc2_document_without_placeholders_still_delivers(self):
        result = json.loads(delivery_guard(valid_args()))
        self.assertTrue(result["delivery_allowed"], result["errors"])

    def test_empty_source_placeholder_is_caught(self):
        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "Law per {{source:}} here."}]
        )
        self._with_section_results(args, [self._section_result("D1:1", "", "S")])
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("{{source:}}" in error for error in result["errors"]), result["errors"])

    def test_duplicate_placeholders_emit_one_error_each(self):
        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "[DUP_TOKEN] and [DUP_TOKEN] per {{source:S-NOPE-1}} and {{source:S-NOPE-1}}."}]
        )
        self._with_section_results(args, [self._section_result("D1:1", "S-NOPE-1", "S")])
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertEqual(len([e for e in result["errors"] if "[DUP_TOKEN]" in e]), 1, result["errors"])
        self.assertEqual(len([e for e in result["errors"] if "S-NOPE-1" in e]), 1, result["errors"])

    def test_markdown_link_labels_are_not_placeholders(self):
        args = self._args_with_sections(
            [{"heading": "S", "body_markdown": "See [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj). Claim for [CLIENT_NAME]."}]
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertFalse(any("[GDPR]" in error for error in result["errors"]), result["errors"])
        self.assertTrue(any("[CLIENT_NAME]" in error for error in result["errors"]))


class DocumentSectionCitationTests(unittest.TestCase):
    def _document_args(self):
        args = valid_args()
        args["deliverable"]["sections"] = [
            {
                "heading": "Executive summary",
                "body_markdown": "Applicable law per {{source:S-ROM-I-4}}.",
            },
            {
                "heading": "Enforcement outlook",
                "body_markdown": "Enforcement per {{source:S-LUGANO-ENFORCEMENT}}.",
            },
        ]
        return args

    def _section_result(self, claim_ref, source_ref, heading, status="MATCH"):
        return {
            "claim_ref": claim_ref,
            "source_ref": source_ref,
            "citation_as_written": "art. 1",
            "citation_normalised": "Article 1",
            "exists": "yes",
            "status": status,
            "note": "",
            "section": heading,
        }

    def _with_section_results(self, args, results):
        args["citation"]["results"].extend(results)
        args["citation"]["summary"]["match"] += len(results)
        return args

    def test_missing_section_result_blocks_and_names_the_section(self):
        args = self._with_section_results(
            self._document_args(),
            [self._section_result("D1:1", "S-ROM-I-4", "Executive summary")],
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(
            any('Section "Enforcement outlook"' in error and "missing citation result"
                in error for error in result["errors"]),
            result["errors"],
        )

    def test_result_for_wrong_section_does_not_satisfy_the_requirement(self):
        args = self._with_section_results(
            self._document_args(),
            [self._section_result("D1:1", "S-ROM-I-4", "Enforcement outlook")],
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(
            any('Section "Executive summary"' in error for error in result["errors"]),
            result["errors"],
        )

    def test_mismatch_in_section_blocks_with_section_granular_error(self):
        args = self._with_section_results(
            self._document_args(),
            [
                self._section_result("D1:1", "S-ROM-I-4", "Executive summary"),
                self._section_result("D2:1", "S-LUGANO-ENFORCEMENT", "Enforcement outlook",
                                     status="MISMATCH"),
            ],
        )
        args["citation"]["summary"]["match"] -= 1
        args["citation"]["summary"]["mismatch"] = 1
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(
            any('Section "Enforcement outlook"' in error and "MISMATCH" in error.upper()
                for error in result["errors"]),
            result["errors"],
        )

    def test_result_referencing_unknown_section_fails_closed(self):
        args = self._with_section_results(
            self._document_args(),
            [self._section_result("D1:1", "S-ROM-I-4", "No such section")],
        )
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("unknown section" in error for error in result["errors"]))

    def test_fully_verified_document_delivers(self):
        args = self._with_section_results(
            self._document_args(),
            [
                self._section_result("D1:1", "S-ROM-I-4", "Executive summary"),
                self._section_result("D2:1", "S-LUGANO-ENFORCEMENT", "Enforcement outlook"),
            ],
        )
        result = json.loads(delivery_guard(args))
        self.assertTrue(result["delivery_allowed"], result["errors"])

    def test_malformed_citation_result_fails_closed_without_exception(self):
        args = valid_args()
        del args["citation"]["results"][0]["status"]
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("schema" in error.lower() for error in result["errors"]))

    def test_duplicate_section_headings_fail_closed(self):
        args = self._document_args()
        args["deliverable"]["sections"][1]["heading"] = "Executive summary"
        result = json.loads(delivery_guard(args))
        self.assertFalse(result["delivery_allowed"])
        self.assertTrue(any("Duplicate section heading" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main()
