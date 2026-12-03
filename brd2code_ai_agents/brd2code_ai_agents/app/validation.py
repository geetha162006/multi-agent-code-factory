import ast, re
from app.schemas import RequirementSet, CodeGenerationResult, TestSuite

ALLOWED_IMPORTS = {"decimal", "math", "re", "typing", "datetime", "collections", "dataclasses", "enum"}

def validate_requirement_set(rs: RequirementSet):
    ids = [r.requirement_id for r in rs.requirements]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate requirement IDs.")
    if not any(r.type in {"functional", "business_rule"} for r in rs.requirements):
        raise ValueError("At least one functional or business_rule requirement is required.")
    if rs.interface is None or not rs.interface.functions:
        raise ValueError("Interface with at least one function is required.")
    for issue in rs.issues:
        unknown = set(issue.related_requirement_ids) - set(ids)
        if unknown: raise ValueError(f"Issue references unknown requirements: {unknown}")
    return True

def validate_code(result: CodeGenerationResult, rs: RequirementSet):
    tree = ast.parse(result.source_code)
    functions = {n.name: n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for spec in rs.interface.functions:
        if spec.name not in functions:
            raise ValueError(f"Missing required function: {spec.name}")
        node = functions[spec.name]
        actual = [a.arg for a in node.args.args]
        expected = [p.name for p in spec.parameters]
        if actual != expected:
            raise ValueError(f"{spec.name} parameters must be {expected}, got {actual}")
        if not ast.get_docstring(node):
            raise ValueError(f"{spec.name} needs a docstring.")
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name.split(".")[0] for a in node.names] if isinstance(node, ast.Import) else [(node.module or "").split(".")[0]]
            bad = set(names) - ALLOWED_IMPORTS
            if bad: raise ValueError(f"Forbidden imports: {sorted(bad)}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"exec","eval","print","input","open","__import__"}:
            raise ValueError(f"Forbidden call: {node.func.id}")
    valid_ids = {r.requirement_id for r in rs.requirements}
    mapped = set()
    for m in result.function_mappings:
        if m.function_name not in functions: raise ValueError(f"Mapping to undefined function {m.function_name}")
        if set(m.requirement_ids) - valid_ids: raise ValueError("Unknown requirement ID in function mapping.")
        mapped.update(m.requirement_ids)
    unimplemented = {x.requirement_id for x in result.unimplemented}
    if mapped | unimplemented != valid_ids:
        raise ValueError(f"Every requirement must be mapped or unimplemented. Missing: {valid_ids - (mapped | unimplemented)}")
    return True

def assemble_tests(suite: TestSuite, rs: RequirementSet) -> str:
    valid_ids = {r.requirement_id for r in rs.requirements}
    names = set()
    chunks = ["import pytest", "from solution import *", ""]
    for test in suite.tests:
        if test.name in names: raise ValueError(f"Duplicate test name: {test.name}")
        names.add(test.name)
        if set(test.requirement_ids) - valid_ids: raise ValueError(f"Unknown requirement IDs in {test.name}")
        tree = ast.parse(test.code)
        funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
        if len(funcs) != 1 or funcs[0].name != test.name:
            raise ValueError(f"{test.name}: code must contain exactly its named test function")
        chunks.append(test.code.strip())
        chunks.append("")
    for req in rs.requirements:
        if req.type == "business_rule" and not any(req.requirement_id in t.requirement_ids for t in suite.tests):
            if not any(x.requirement_id == req.requirement_id for x in suite.untestable):
                raise ValueError(f"Business rule {req.requirement_id} needs a test or untestable reason.")
    return "\n".join(chunks)
