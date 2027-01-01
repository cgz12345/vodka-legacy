import unittest
from scan import scan

def create(name, lo, hi, index, space=2, nonuniform="false"):
    return f"%{name} = call %dx.types.Handle @dx.op.createHandleFromBinding(i32 217, %dx.types.ResBind {{ i32 {lo}, i32 {hi}, i32 {space}, i8 1 }}, i32 {index}, i1 {nonuniform})"

def annotate(name, source, props=4107):
    return f"%{name} = call %dx.types.Handle @dx.op.annotateHandle(i32 216, %dx.types.Handle %{source}, %dx.types.ResourceProperties {{ i32 {props}, i32 0 }})"

def store(name, offset, mask=7, a="1", b="2", c="3", d="undef", align=4):
    return f"call void @dx.op.rawBufferStore.i32(i32 140, %dx.types.Handle %{name}, i32 {offset}, i32 undef, i32 {a}, i32 {b}, i32 {c}, i32 {d}, i8 {mask}, i32 {align})"

class TestScan(unittest.TestCase):
    def test_exact_and_refusals(self):
        text = "\n".join(["define void @main() {",
            create("one",7,7,7), annotate("a","one"),
            store("a",4), store("a",8,1),
            store("a","%dynamic"), store("a",4,7,c="undef"),
            store("a",2), store("a",4294967292),
            create("two",10,10,10), annotate("b","two",0x500B), store("b",4),
            create("array",7,9,7), annotate("c","array"), store("c",4),
            create("wrong",7,7,8), annotate("d","wrong"), store("d",4),
            create("nonuniform",7,7,7,nonuniform="true"), annotate("e","nonuniform"), store("e",4),
            create("typed",7,7,7), annotate("f","typed",4106), store("f",4),
            "%phi = phi %dx.types.Handle [ %a, %x ], [ %b, %y ]", store("phi",4),
            "}", "define void @other() {", store("a",4), "}"])
        r=scan(text,7,2,4)
        self.assertEqual(r["known_other_register_sites"],1)
        self.assertEqual(r["unresolved_raw_store_sites"],10)
        self.assertEqual(len(r["static_raw_store_sites"]),2)
        self.assertTrue(r["static_raw_store_sites"][0]["single_site_covers_12"])
        self.assertEqual(r["static_raw_store_sites"][1]["argument_overlap_dwords"],[8])
        self.assertFalse(r["static_raw_store_sites"][1]["single_site_covers_12"])
        self.assertIn("no guarantee",r["proof"])
    def test_invalid(self):
        for reg,space,at in [(256,2,0),(7,256,0),(7,2,1),(7,2,2**32-4)]:
            with self.assertRaises(ValueError): scan("",reg,space,at)

if __name__ == "__main__":
    unittest.main()
