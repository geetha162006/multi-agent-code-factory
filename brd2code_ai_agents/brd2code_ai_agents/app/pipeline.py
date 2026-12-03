import json, os, uuid, re
from datetime import datetime, timezone
from pathlib import Path
from app.agents import BRDAnalysisAgent, CodingAgent, TestingAgent
from app.parser import parse_brd, sectioned_content
from app.schemas import RequirementSet, Requirement, Issue
from app.validation import validate_requirement_set, validate_code, assemble_tests
from app.persistence import Store
from app.executor import execute_tests

def normalise(s): return re.sub(r"\s+", " ", s).strip()

class Pipeline:
    def __init__(self, store=None, model=None):
        self.store = store or Store()
        self.model_name = os.getenv("LLM_MODEL", "openai:gpt-4o-mini")
        self.analysis = BRDAnalysisAgent(model)
        self.coder = CodingAgent(model)
        self.tester = TestingAgent(model)

    def run(self, brd_path, proceed_with_issues=False, auto_approve=False, approve=None):
        run_id = str(uuid.uuid4())
        self.store.create_run(run_id, Path(brd_path).name, self.model_name)
        outdir = Path("runs") / run_id
        outdir.mkdir(parents=True, exist_ok=True)
        report = {"run_id":run_id, "brd_file":Path(brd_path).name, "model":self.model_name, "stages":[]}
        try:
            parsed = parse_brd(brd_path)
            report["brd"] = parsed.model_dump(mode="json")
            self.store.update(run_id, brd_json=parsed.model_dump(mode="json"))
            report["stages"].append({"stage":"parse","status":"succeeded"})
            raw = self.analysis.run(parsed.title, sectioned_content(parsed))
            reqs = []
            for i, r in enumerate(raw.requirements, 1):
                refs=[]
                for src in r.sources:
                    section = next((s for s in parsed.sections if s.section_id == src.section_id), None)
                    quote_ok = bool(section and normalise(src.source_quote) in normalise(section.text))
                    refs.append(src.model_copy())
                    if not quote_ok:
                        # Retain the evidence, but mark traceability unverified.
                        pass
                trace = "verified" if refs and all(
                    (next((s for s in parsed.sections if s.section_id == x.section_id), None) is not None and
                     normalise(x.source_quote) in normalise(next(s for s in parsed.sections if s.section_id == x.section_id).text))
                    for x in refs) else "unverified"
                reqs.append(Requirement(requirement_id=f"REQ-{i:03d}", type=r.type,
                    statement=r.statement, acceptance_criteria=r.acceptance_criteria, sources=refs, traceability=trace))
            issues = [Issue(issue_id=f"ISS-{i:03d}", type=x.type, severity=x.severity,
                      description=x.description, sources=x.sources) for i,x in enumerate(raw.issues,1)]
            if not parsed.has_interface_section and not any(i.type=="missing_information" for i in issues):
                issues.append(Issue(issue_id=f"ISS-{len(issues)+1:03d}", type="missing_information",
                    severity="blocking", description="Required Interface section is missing."))
            rs = RequirementSet(run_id=run_id, requirements=reqs, interface=raw.interface, issues=issues)
            report["requirements"] = rs.model_dump(mode="json")
            self.store.update(run_id, requirements_json=rs.model_dump(mode="json"))
            report["stages"].append({"stage":"analysis","status":"succeeded"})
            if any(i.severity=="blocking" for i in rs.issues) and not proceed_with_issues:
                report["status"]="blocked"; report["reason"]="Blocking issue(s); use --proceed-with-issues only after reviewing."
                return self._finish(run_id, outdir, report, "blocked")
            validate_requirement_set(rs)
            generated = self.coder.run(rs)
            validate_code(generated, rs)
            (outdir/"solution.py").write_text(generated.source_code, encoding="utf-8")
            self.store.update(run_id, code=generated.source_code)
            report["code_generation"] = generated.model_dump(mode="json")
            report["stages"].append({"stage":"coding","status":"succeeded"})
            suite = self.tester.run(rs)
            tests = assemble_tests(suite, rs)
            (outdir/"test_solution.py").write_text(tests, encoding="utf-8")
            self.store.update(run_id, tests=tests)
            report["test_suite"] = suite.model_dump(mode="json")
            report["stages"].append({"stage":"testing","status":"succeeded"})
            print("\n--- Generated solution.py ---\n" + generated.source_code)
            approved = auto_approve and str(Path(brd_path).as_posix()).startswith("data/")
            if not approved:
                decision = approve if approve is not None else input("\nExecute generated tests? Review code above. [y/N]: ").strip().lower() == "y"
                if not decision:
                    report["status"]="rejected"
                    return self._finish(run_id, outdir, report, "rejected")
            execution = execute_tests(generated.source_code, tests, int(os.getenv("EXECUTION_TIMEOUT_SECONDS","30")))
            report["execution"] = execution.model_dump(mode="json")
            self.store.update(run_id, execution_json=execution.model_dump(mode="json"))
            statuses={}
            by_test={o.test_name:o.outcome for o in execution.outcomes}
            for req in rs.requirements:
                linked=[t for t in suite.tests if req.requirement_id in t.requirement_ids]
                outcomes=[by_test.get(t.name, "unverified") for t in linked]
                statuses[req.requirement_id] = ("failed" if any(x in {"failed","error"} for x in outcomes)
                    else "verified" if outcomes and all(x=="passed" for x in outcomes) and execution.status=="ok"
                    else "unverified")
            report["requirement_status"] = statuses
            report["status"] = "completed" if execution.status=="ok" else "execution_error"
            report["stages"].append({"stage":"execution","status":execution.status})
            return self._finish(run_id, outdir, report, report["status"])
        except Exception as exc:
            report["status"]="failed"; report["error"]=f"{type(exc).__name__}: {exc}"
            return self._finish(run_id, outdir, report, "failed")

    def _finish(self, run_id, outdir, report, status):
        report["status"]=status
        report["finished_at"]=datetime.now(timezone.utc).isoformat()
        path=outdir/"final_report.json"
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        self.store.update(run_id, status=status, finished_at=report["finished_at"], report_json=report,
                          error=report.get("error"))
        print(json.dumps({"run_id":run_id,"status":status,
              "requirements":len(report.get("requirements",{}).get("requirements",[])),
              "report":str(path)}, indent=2))
        return report
