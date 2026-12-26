from io import BytesIO
from markdown_pdf import MarkdownPdf, Section

def format_report(report):
    import re

    lines = report.splitlines()
    output = []
    i = 0

    def get_cells(line):
        return [
            cell.strip()
            for cell in re.split(
                r"(?<!\\)\|", line.strip().strip("|")
            )
        ]

    while i < len(lines):
        if not lines[i].strip().startswith("|"):
            output.append(lines[i])
            i += 1
            continue

        table = []

        while i < len(lines) and lines[i].strip().startswith("|"):
            table.append(lines[i])
            i += 1

        rows = [get_cells(line) for line in table]
        headers = rows[0]
        data = rows[2:]

        if (
            len(rows) >= 3
            and all(re.fullmatch(r":?-{3,}:?", c) for c in rows[1])
            and all(len(row) == len(headers) for row in rows)
            and any("•" in cell for row in data for cell in row[1:])
        ):
            for row in data:
                output.append(f"#### {row[0]}")
                output.append("")

                for label, cell in zip(headers[1:], row[1:]):
                    output.append(f"**{label.strip('*')}**")

                    if "•" in cell:
                        for item in cell.split("•"):
                            if item.strip():
                                output.append(f"- {item.strip()}")
                    else:
                        output.append(cell)

                    output.append("")
        else:
            output.extend(table)

    return "\n".join(output)
def generate_pdf(title, report):

    pdf = MarkdownPdf(toc_level=2)

    content = (
        f"# RADAR\n\n"
        f"## {title}\n\n"
        + report
    )

    css = """
    body {
        font-size: 10pt;
        color: #263238;
    }

    h1 {
        color: #14532d;
    }

    h2, h3 {
        color: #166534;
    }

    table, th, td {
        border: 1px solid #cbd5e1;
    }

    th {
        background-color: #dcfce7;
    }

    th, td {
        padding: 5px;
    }
    """

    import re

    css += """
    body {
        font-family: sans-serif;
        font-size: 11pt;
        line-height: 1.35;
    }
    h1, h2, h3, h4 {
        color: #14532d;
    }
    table, th, td {
        border: 0.5pt solid #c6d0cc;
    }
    th, td {
        padding: 6pt;
        vertical-align: top;
    }
    th {
        background-color: #e5f1e9;
        color: #14532d;
    }
    """

    sections = re.split(
                r"(?mi)(?=^[ \t]*(?:#{1,3}[ \t]+|\*\*)(?:\d+(?:\.\d+)*[.)]?[ \t]+|Marketing Mix\b|Brand Positioning Statement\b|News Sources\b|Conclusion\b|Closing Note\b))",
        content
    )

    for section in sections:
        if section.strip():
            pdf.add_section(
                Section(section, paper_size="A4"),
                user_css=css
            )

    pdf.meta["title"] = title
    pdf.meta["author"] = "RADAR"

    buffer = BytesIO()

    pdf.save_bytes(buffer)

    return buffer.getvalue()