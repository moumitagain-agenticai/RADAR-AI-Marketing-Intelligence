"""Offline presentation regression: no live AI or news calls."""
from services.intelligence_display import format_intelligence_display,report_mode,generate_intelligence_pdf

def main():
    r=("**Evidence review status:** Controlled strategy draft from dated evidence; human approval needed.\n\n"
       "## Main finding\n"
       "Product background (Profile P2, P3). Announcement (Source 1).\n\n"
       "## News Sources\n\n"
       "1. [Example headline](https://example.com/story)\n   - Publisher: Example News\n   - Published: 2026-01-01\n\n"
       "## Company Background Sources\n\n"
       "- (Profile P2) [CLX1](https://www.cynlr.com/) - CynLr.\n"
       "- (Profile P3) [CyRo](https://www.cynlr.com/products/cyro) - CynLr.")
    out=format_intelligence_display(r)
    assert "(Profile P2" not in out and "(Source 1)" not in out
    assert "[CynLr CLX1 product description](https://www.cynlr.com/)" in out
    assert "[Example headline](https://example.com/story)" in out
    assert "Full articles not independently verified" in out
    assert "Controlled strategy draft" in report_mode(r)
    unresolved=format_intelligence_display(r.replace("P2, P3","P999"))
    assert "unresolved evidence reference" in unresolved and "manual review" in unresolved
    assert "AI-reviewed draft" in report_mode(r.replace("Controlled strategy draft from dated evidence; human approval needed.","AI evidence review completed (0 corrections applied); independent verification required."))
    assert "withheld" in report_mode(r.replace("Controlled strategy draft from dated evidence; human approval needed.","Quality gate withheld draft; no verified analysis released."))
    assert generate_intelligence_pdf("Example",out,report_mode(r)).startswith(b"%PDF")
    print("Agents 1–3: readable source labels, collected source links, unresolved-reference notice, truthful review-mode PDF footer: PASS")

if __name__=="__main__":main()
