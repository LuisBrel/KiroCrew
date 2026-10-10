// composer_readback.js - read-only: what the LinkedIn composer holds right now.
// Run it with `await page.evaluate(<this file's text>)` and save the result as JSON;
// then `python3 tools/linkedin/format_post.py --verify <formatted.txt> --readback <that.json>`.
// It reads the editor model (Quill's getText) and the DOM, one line per block, and
// writes nothing. Which editor: the focused one, else the one in the open dialog,
// else the only one on the page; anything else is "ambiguous".
(() => {
  const all = Array.from(document.querySelectorAll(".ql-editor"));
  const focused = document.activeElement && document.activeElement.closest
    ? document.activeElement.closest(".ql-editor") : null;
  const inDialog = all.filter((el) => el.closest("[role='dialog']"));
  const editor = focused || (inDialog.length === 1 ? inDialog[0] : null) || (all.length === 1 ? all[0] : null);
  if (!editor) {
    return { source: all.length ? "ambiguous" : "none", editors: all.length, quillText: null, blocks: [] };
  }
  const lineOf = (block) => {
    let text = "";
    const walk = (node) => {
      node.childNodes.forEach((child, index) => {
        if (child.nodeType === 3) {
          text += child.nodeValue;
        } else if (child.nodeName === "BR") {
          // A trailing <br> is the placeholder of an empty or ending block, not a line break.
          if (!(node === block && index === node.childNodes.length - 1)) text += "\n";
        } else {
          walk(child);
        }
      });
    };
    walk(block);
    return text;
  };
  const blocks = Array.from(editor.children).map(lineOf);
  const container = editor.closest(".ql-container");
  const quill = container && container.__quill;
  return {
    source: quill ? "quill" : "dom",
    editors: all.length,
    empty: editor.classList.contains("ql-blank"),
    quillText: quill && typeof quill.getText === "function" ? quill.getText() : null,
    blocks,
  };
})()
