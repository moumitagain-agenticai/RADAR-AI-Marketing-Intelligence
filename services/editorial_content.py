"""Independent evidence-constrained editorial formats; approved sales template is unchanged."""
from services.sales_one_pager import (
    sales_evidence, SOLUTION, CARDS, PROOF, DEMO_SOURCE, CONTACT_PAGE,
)

FORMATS = {"LinkedIn post", "B2B outreach email", "Product brochure", "Technical blog", "Technical explainer"}

def b(text, kind="paragraph", *tags, **extra):
    return dict(text=text, kind=kind, tags=list(tags), **extra)

def section(text):
    return b(text, "heading")

def page(text):
    return b(text, "page_title")

def claim_block(c):
    return b(" ".join(q["copy"] for q in c), "paragraph", "solution", "brand", "feature", "evidence", "usp")

def source(label, url):
    return b(label, "official_link", url=url)

def grid(headers, rows, *tags, kind="visual_table"):
    text = "\n".join(" | ".join(row) for row in [headers, *rows])
    return b(text, kind, *tags, headers=headers, rows=rows)

def flow(items):
    text = "Illustrative evaluation sequence (not an internal product architecture):\n" + " → ".join(label + ": " + desc for label, desc in items)
    return b(text, "flow", "application", items=items)

def is_vision(a):
    return a["company"] == "CynLr" and a["key"] == "vision"

def evidence_for(a,c,fmt):
    if not is_vision(a):
        return c
    records=sales_evidence()
    return records[:1] if fmt == "B2B outreach email" else records[:3] if fmt == "LinkedIn post" else records[:5]

def short_hook(a,p):
    if is_vision(a):
        return ("What happens when the next part looks nothing like the last?" if p["hook"]=="question"
                else "One new component. A different surface. Another challenge for the automation team.")
    return a["hook"] if p["hook"]=="question" else a["scenario"]

def audience_lens(a,r):
    return "Evaluation focus: " + r["priority"] + "."

def feature_rows(a,c):
    if is_vision(a):
        return [
            ["Shiny or reflective parts", CARDS[0][2], "Check whether challenging finishes can be perceived in the actual cell."],
            ["Changes in lighting", CARDS[1][2], "Test vision in the working environment before planning a rollout."],
            ["Depth and movement", CARDS[2][2], "Explore moving or unfamiliar objects; confirm applicability to CLX1."],
        ]
    return [[q["feature"],q["copy"],"Evaluate the capability against the representative task and agreed acceptance criteria."] for q in c]

def technical_flow(a):
    if is_vision(a):
        return flow([("Observe","Gather information about the part."),
                     ("Interpret","Evaluate shape, position and orientation."),
                     ("Act & test","Assess grasping and handling in the complete system.")])
    return flow([("Define","Describe the task and environment."),
                 ("Assess","Match reviewed capabilities to the task."),
                 ("Test","Evaluate the complete workflow against agreed criteria.")])

def proof(a,c):
    if is_vision(a):
        return [section("A company-reported exhibition demonstration"),
                b(PROOF,"paragraph","evidence"),
                source("Read the company's demonstration report",DEMO_SOURCE)]
    return [section("What the source establishes"),
            b("These are manufacturer descriptions or announcements. They do not establish factory performance, commercial availability or a measured customer outcome."),
            *[source(q["publisher"]+" — "+q["feature"],q["source"]) for q in c]]

def linkedin(a,c,p,r,call):
    if is_vision(a):
        return [
            b(short_hook(a,p),"lead","hook"),
            b("A shiny finish or unfamiliar shape can complicate robot handling. For the people running the line, that means another condition to check before moving ahead.","paragraph","pain","impact"),
            claim_block(c[:1]),
            b(c[1]["copy"],"social_bullet","feature","usp","evidence"),
            b(c[2]["copy"],"social_bullet","feature","usp","evidence"),
            b("The opportunity? Explore a wider range of parts and simpler changeovers — then test that potential on your own line.","paragraph","benefit","value","application"),
            b("What part gives your team the most trouble? Share your application challenge to start a technical conversation.","paragraph","audience","cta"),
            b("#RoboticVision #IndustrialAutomation #Manufacturing","hashtags"),
        ]
    return [
        b(short_hook(a,p),"lead","hook"),
        b(a["pain"]+" "+a["impact"],"paragraph","pain","impact"),
        claim_block(c),
        b(a["use_case"],"paragraph","application"),
        b(a["benefit"],"paragraph","benefit","value"),
        b(r["question"]+" "+call[1],"paragraph","audience","cta"),
        b(" ".join("#"+t for t in a["tags"]),"hashtags"),
    ]

def email(a,c,p,r,call):
    if is_vision(a):
        return [
            b("Subject: Could changing parts be slowing down your line?","subject","hook"),
            b("Hi [First name],"),
            b("When a new part arrives with a different shape or finish, does your team need to rethink how the robot handles it?","paragraph","hook","pain","application","audience"),
            claim_block(c),
            b("For a cell handling different components, could the team work with more parts and simpler changeovers? Those are goals we can explore against your application, not promises.","paragraph","impact","benefit","value"),
            b("Could we discuss one representative part and what your team needs to achieve?","paragraph","cta"),
            b("Best regards,\n[Your name]\n[Company / title]"),
        ]
    return [
        b("Subject: "+a["email_subject"],"subject","hook"),b("Hi [First name],"),
        b(a["email_pain"],"paragraph","hook","pain","application","audience"),
        claim_block(c),
        b(a["benefit"],"paragraph","impact","benefit","value"),
        b(call[1],"paragraph","cta"),b("Best regards,\n[Your name]\n[Company / title]"),
    ]

def brochure(a,c,p,r,call):
    vision=is_vision(a)
    lead="When every part is different, vision matters." if vision else a["headline"]
    story=("A polished component arrives alongside differently shaped parts. Your team must work out what the robot can see and what it can reliably handle. That's the point where flexibility becomes a real engineering question." if vision else a["scenario"])
    summary=claim_block(c[:1] if vision else c)
    return [
        b(a["label"],"kicker","brand"),
        b(lead,"hero","hook"),
        b(story,"lead","hook","application","pain","impact"),
        b("Meet the technology","heading"),
        summary,
        b("What could change for your team?","heading"),
        b(("Explore a wider mix of parts, simpler changeovers and better use of equipment. These are goals to evaluate on your line; outcomes depend on the application." if vision else a["benefit"]),"callout","value","benefit"),
        b(r["question"],"paragraph","audience"),
        b("Start with a real application","heading"),
        technical_flow(a),
        page("Capabilities that matter"),
        b("From features to application value","lead","usp"),
        grid(["Customer challenge / capability","Published description","What to evaluate"],feature_rows(a,c),"feature","usp","evidence","benefit"),
        section("Understand the engineering principle"),
        b(a["technical"] if not vision else "Perception is gathering information about an object — such as where it is and how it is oriented. Manipulation is the physical task of grasping or moving it. Evaluating the two together helps a team understand whether a complete robot system suits its application."),
        b("Confirm the task, environment, tooling and integration requirements with the product team. Published capabilities are not measured results on your factory line.","callout"),
        section("Two questions before you invest time in a pilot"),
        grid(["Question","What to check","Evidence to collect"],[
            ["Can it perceive?","Representative objects, surface finishes and operating conditions.","Observations under the conditions of the actual task."],
            ["Can it handle?","Gripper, robot motion, integration and task completion.","Repeatable test outcomes compared with defined acceptance criteria."]
        ] if vision else [
            ["Does the capability fit?","Map the intended task and operating environment.","Representative input and acceptance criteria."],
            ["Can it integrate?","Assess the complete workflow, tooling and interfaces.","Test observations and integration requirements."]
        ],"application"),
        page("From interest to a technical discussion"),
        section("Explore an application"),
        b(a["use_case"] if not vision else "Illustrative example: a cell receives a batch of parts with varying surface finishes and orientations. First evaluate whether representative objects can be recognized under the working lighting. Then assess whether the integrated robot and tooling can pick and place the parts to the acceptance criteria.","paragraph","application"),
        *proof(a,c),
        section("Plan the evaluation"),
        b(a["validation"]),
        b(audience_lens(a,r),"callout","audience"),
        section("Prepare for the conversation"),
        b("Choose a representative part or task, describe the present process and agree what success must look like. Share these details with the technical team rather than relying on assumed performance."),
        b(call[0]+"\n"+call[1],"cta_panel","cta"),
    ]

def blog(a,c,p,r,call):
    vision=is_vision(a)
    return [
        b("Why robots struggle with unfamiliar parts — and where Object Intelligence fits" if vision else a["headline"],"title","hook"),
        b(short_hook(a,p),"lead","hook"),
        b("Imagine a line set up to work with a familiar component. Then a part turns up at a different angle, or a surface reflects the lights. The question is no longer just how the robot moves, but whether it can get useful information about the object." if vision else a["scenario"],"paragraph","application","pain"),
        section("Why variation matters on the shop floor"),
        b(a["pain"]+" "+a["impact"],"paragraph","pain","impact"),
        section("A different starting point: understand the task"),
        b(a["solution"],"paragraph","solution"),
        claim_block(c[:1] if vision else c),
        b("Seeing a part and handling it are different problems. Knowing where the part is does not establish that the gripper can hold it, or that the robot can move it safely." if vision else a["technical"]),
        technical_flow(a),
        page("Put the concept to work"),
        b("Three questions for your evaluation" if vision else "Match capabilities to your requirements","heading"),
        grid(["Application question","Published capability","Practical check"],feature_rows(a,c),"feature","usp","evidence","benefit"),
        section("An example to discuss with engineering"),
        b(a["use_case"]+" "+a["benefit"],"paragraph","application","benefit","value"),
        *proof(a,c),
        section("Start with an agreed baseline"),
        b(a["validation"]),
        b("Before making an investment decision, "+r["evaluation"]+".","callout","audience"),
        b(call[1],"paragraph","cta"),
    ]

def explainer(a,c,p,r,call):
    vision=is_vision(a)
    return [
        b("How Object Intelligence fits into robotic handling" if vision else a["label"]+": how to think about the system","title","brand","hook"),
        b("How does a robot know what it is looking at — and what to do next?" if vision else short_hook(a,p),"lead","hook"),
        b("Think of picking up an unfamiliar component: you first locate it, understand how it is positioned, then decide how to hold it. Robotic systems face related perception and physical handling questions." if vision else a["scenario"],"paragraph","pain","application"),
        b(a["pain"]+" "+a["impact"],"paragraph","pain","impact"),
        section("The idea in simple terms"),
        technical_flow(a),
        section("Where the technology fits"),
        claim_block(c[:1] if vision else c),
        grid(["Term","Meaning","Why it matters"],[
                ["Perception","Information about an object's position, orientation and properties.","Helps with decisions about the object."],
                ["Manipulation","The physical act of grasping or moving an object.","Requires the complete robot, tooling and task to be assessed."],
                ["Acceptance test","A defined test with representative parts and conditions.","Separates observed results from assumptions."]
            ],"application",kind="visual_table") if vision else b(a["technical"],"callout"),
        page("A worked example and the limits"),
        section("Example: what to test"),
        b("Suppose a cell receives three representative part types with different finishes. The team checks perception under the working lights, assesses whether tooling can hold the parts, and records whether the integrated workflow meets the agreed criteria. This example is hypothetical, not a reported deployment." if vision else a["use_case"],"paragraph","application"),
        grid(["Challenge / capability","Published description","Check before use"],feature_rows(a,c),"feature","usp","evidence","benefit"),
        b(a["benefit"],"callout","benefit","value"),
        *proof(a,c),
        section("Questions to ask before a pilot"),
        b(a["validation"]),
        b(r["question"]+" "+call[1],"paragraph","audience","cta"),
    ]

EDITORS={"LinkedIn post":linkedin,"B2B outreach email":email,"Product brochure":brochure,"Technical blog":blog,"Technical explainer":explainer}
