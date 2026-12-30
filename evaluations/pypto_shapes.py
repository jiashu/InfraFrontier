"""Compatibility entry point for an optional case study."""
if __name__ == "__main__":
    import runpy
    runpy.run_module("examples.case_studies.pypto_shapes",run_name="__main__")
else:
    from examples.case_studies.pypto_shapes import *
