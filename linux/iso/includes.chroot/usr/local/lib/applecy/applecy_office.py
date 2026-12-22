"""Small editable OpenDocument starters for Pathfinder and the desktop."""
from functools import lru_cache
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

BODIES = {
    "text": '<text:p/>',
    "spreadsheet": '<table:table table:name="1"><table:table-column/><table:table-row><table:table-cell/></table:table-row></table:table>',
    "presentation": '<draw:page draw:name="1" draw:master-page-name="Ocean"/>',
}
NS = 'urn:oasis:names:tc:opendocument:xmlns:'


@lru_cache(maxsize=3)
def blank(kind):
    ns = " ".join(f'xmlns:{key}="{NS}{name}:1.0"' for key, name in (
        ("office","office"), ("text","text"), ("table","table"), ("draw","drawing"),
        ("style","style"), ("fo","xsl-fo-compatible")))
    mime = "application/vnd.oasis.opendocument." + kind
    content = f"""<office:document-content {ns} office:version="1.3">
    <office:body><office:{kind}>{BODIES[kind]}</office:{kind}></office:body></office:document-content>"""
    styles = f"""<office:document-styles {ns} office:version="1.3">
    <office:automatic-styles><style:page-layout style:name="Wide">
    <style:page-layout-properties fo:page-width="28cm" fo:page-height="15.75cm" style:print-orientation="landscape"/>
    </style:page-layout></office:automatic-styles>
    <office:master-styles><style:master-page style:name="Ocean" style:page-layout-name="Wide"/></office:master-styles>
    </office:document-styles>"""
    files = {"content.xml": content}
    if kind == "presentation":
        files["styles.xml"] = styles
    manifest = f'<manifest:manifest xmlns:manifest="{NS}manifest:1.0" manifest:version="1.3">'
    for path, media in [("/", mime)] + [(file, "text/xml") for file in files]:
        manifest += f'<manifest:file-entry manifest:full-path="{path}" manifest:media-type="{media}"/>'
    files["META-INF/manifest.xml"] = manifest + "</manifest:manifest>"
    result = BytesIO()
    with ZipFile(result, "w") as archive:
        archive.writestr("mimetype", mime)
        for file, xml in files.items():
            archive.writestr(file, xml, compress_type=ZIP_DEFLATED)
    return result.getvalue()


def editor(uri):
    if uri.lower().endswith((".ods", ".odp", ".odt")):
        return ("/usr/bin/libreoffice", uri)
    return ("/usr/local/lib/applecy/applecy-editor", uri)
