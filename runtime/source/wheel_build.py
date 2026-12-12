"""Package the operationally inert private research subset only."""
from setuptools.command.build_py import build_py

MODULES = {
    "ffbbp._commands": {"advance_runtime"},
    "scripts": {"d24bd_guarded_worker", "d24ba_worker", "p1_c4_native_worker"},
    "tools": {
        "verify_b017_n16_independent", "verify_b017_n18_independent",
        "verify_d24bc_independent", "verify_d24bd_independent",
        "verify_p1_d24bc_independent", "verify_p1_d24bd_independent",
        "verify_p1_product_admission_independent",
    },
}


class RuntimeBuild(build_py):
    def find_package_modules(self, package, package_dir):
        modules = super().find_package_modules(package, package_dir)
        if package in MODULES:
            expected = MODULES[package]
            modules = [m for m in modules if m[1] in expected]
            if {m[1] for m in modules} != expected:
                raise ValueError(f"Incomplete private helper package {package}")
        elif package not in {"ffbbp", "ffbbp_research_reference"}:
            # Data locations have no Python code.
            modules = []
        return modules
