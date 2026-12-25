import html
import markdown


def mermaid_format(source, language, css_class, options, md, **kwargs):
    """Convert Mermaid fenced blocks into Mermaid containers."""
    return (
        '<div class="mermaid">\n'
        + html.escape(source)
        + '\n</div>'
    )


def markdown_to_html(body: str) -> str:
    # Markdown extensions
    extensions = [
        "tables",
        "pymdownx.tasklist",
        "pymdownx.arithmatex",
        "pymdownx.superfences",
    ]

    # Extension configurations
    extension_configs = {
        "pymdownx.tasklist": {
            "custom_checkbox": True,
            "clickable_checkbox": True,
        },

        "pymdownx.arithmatex": {
            "generic": True,
        },

        "pymdownx.superfences": {
            "custom_fences": [
                {
                    "name": "mermaid",
                    "class": "mermaid",
                    "format": mermaid_format,
                }
            ]
        },
    }

    # Convert Markdown to HTML
    raw_html = markdown.markdown(
        body,
        extensions=extensions,
        extension_configs=extension_configs,
    )

    # HTML template (not an f-string)
    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {
                font-family: Arial, sans-serif;
                font-size: 14px;
                line-height: 1.6;
                padding: 15px;
                color: #333;
            }

            table {
                border-collapse: collapse;
                width: 100%;
                margin: 15px 0;
            }

            th, td {
                border: 1px solid #ccc;
                padding: 8px;
                text-align: left;
            }

            th {
                background: #f4f4f4;
            }

            pre {
                background: #f4f4f4;
                padding: 12px;
                border-radius: 5px;
                overflow-x: auto;
            }

            code {
                font-family: monospace;
            }

            input[type="checkbox"] {
                margin-right: 8px;
            }

            .mermaid {
                text-align: center;
                margin: 20px 0;
            }

            .arithmatex {
                overflow-x: auto;
                max-width: 100%;
            }

            .task-list-item {
                list-style: none;
                margin: 5px 0;
            }

            .task-list-control {
                cursor: pointer;
            }

            .task-list-control input[type="checkbox"] {
                cursor: pointer;
                margin-right: 8px;
            }
        </style>

        <!-- MathJax configuration -->
        <script>
            window.MathJax = {
                tex: {
                    inlineMath: [['\\\\(', '\\\\)']],
                    displayMath: [['\\\\[', '\\\\]'], ['$$', '$$']]
                },
                options: {
                    skipHtmlTags: [
                        'script', 'noscript', 'style',
                        'textarea', 'pre', 'code'
                    ]
                }
            };
        </script>
        <script defer src="https://cdn.jsdelivr.net/npm/mermaid@latest/dist/mermaid.min.js"></script>
        <script defer src="https://cdn.jsdelivr.net/npm/mathjax@latest/tex-mml-chtml.js"></script>
    </head>
    <body>
        __MARKDOWN_CONTENT__
        <script>
            document.addEventListener("DOMContentLoaded", function() {
                if (typeof mermaid !== "undefined") {

                    mermaid.initialize({
                        startOnLoad: false,
                        theme: "default",
                        securityLevel: "strict"
                    });
                    mermaid.run();
                }
            });
        </script>
    </body>
    </html>
    """

    # Insert converted Markdown in HTML template
    full_doc = html_template.replace(
        "__MARKDOWN_CONTENT__",
        raw_html
    )

    return full_doc

'''
def test_md_to_html(extras):
    markdown_to_html(input_file, output_file)
    # Create iframe
    iframe_tag = f"""
    <html>
        <iframe
            src="{output_file}"
            style="
                width: 100%;
                height: 600px;
                border: 1px solid #ddd;
                border-radius: 5px;
            ">
        </iframe>
    </html>
    """
    f = open("iframe.html", "w")
    f.write(iframe_tag)
    f.close()

    extras.append(pytest_html.extras.html(iframe_tag))
'''
"""
https://markdownviewer.pages.dev/
https://markdownlivepreview.com/
https://markdownlivepreview.dev/
"""
