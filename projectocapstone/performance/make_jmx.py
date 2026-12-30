from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, indent, tostring


def node(parent, tag, name, cls=None, gui=None):
    attrs = {"testname": name, "enabled": "true"}
    if cls:
        attrs["testclass"] = cls
    if gui:
        attrs["guiclass"] = gui
    return SubElement(parent, tag, attrs)


def prop(parent, name, value, tag="stringProp"):
    SubElement(parent, tag, {"name": name}).text = str(value)


root = Element("jmeterTestPlan", version="1.2", properties="5.0", jmeter="5.6.3")
tree = SubElement(root, "hashTree")
plan = node(tree, "TestPlan", "Capstone Restoration", "TestPlan", "TestPlanGui")
prop(plan, "TestPlan.serialize_threadgroups", "false", "boolProp")
tree = SubElement(tree, "hashTree")
group = node(tree, "ThreadGroup", "2 users", "ThreadGroup", "ThreadGroupGui")
prop(group, "ThreadGroup.num_threads", "2")
prop(group, "ThreadGroup.ramp_time", "5")
prop(group, "ThreadGroup.on_sample_error", "continue")
loop = SubElement(
    group,
    "elementProp",
    name="ThreadGroup.main_controller",
    elementType="LoopController",
    guiclass="LoopControlPanel",
    testclass="LoopController",
    testname="Loop Controller",
)
prop(loop, "LoopController.continue_forever", "false", "boolProp")
prop(loop, "LoopController.loops", "10")
tree = SubElement(tree, "hashTree")
req = node(tree, "HTTPSamplerProxy", "Restore", "HTTPSamplerProxy", "HttpTestSampleGui")
for key, val in {
    "domain": "127.0.0.1",
    "port": "8000",
    "protocol": "http",
    "path": "/api/restore",
    "method": "POST",
    "connect_timeout": "10000",
    "response_timeout": "90000",
    "DO_MULTIPART_POST": "true",
    "use_keepalive": "true",
}.items():
    prop(req, "HTTPSampler." + key, val)
files = SubElement(
    req, "elementProp", name="HTTPsampler.Files", elementType="HTTPFileArgs"
)
args = SubElement(files, "collectionProp", name="HTTPFileArgs.files")
entry = SubElement(args, "elementProp", name="sample", elementType="HTTPFileArg")
prop(entry, "File.path", "${__P(sample,samples/sample.png)}")
prop(entry, "File.paramname", "file")
prop(entry, "File.mimetype", "image/png")
tree = SubElement(tree, "hashTree")
for name, field, expected in [
    ("HTTP 200", "Assertion.response_code", "200"),
    ("Real model", "Assertion.response_headers", "x-method: model"),
]:
    assertion = node(
        tree, "ResponseAssertion", name, "ResponseAssertion", "AssertionGui"
    )
    items = SubElement(assertion, "collectionProp", name="Asserion.test_strings")
    prop(items, "expected", expected)
    prop(assertion, "Assertion.test_field", field)
    prop(assertion, "Assertion.assume_success", "false", "boolProp")
    prop(assertion, "Assertion.test_type", "16", "intProp")
    if "headers" in field:
        items[0].text = "(?i)x-method: model"
    assertion[-1].text = "2"
    SubElement(tree, "hashTree")
indent(root)
Path("performance/test.jmx").write_bytes(
    tostring(root, encoding="utf-8", xml_declaration=True)
)
