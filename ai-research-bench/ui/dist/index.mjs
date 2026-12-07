// node_modules/lucide-react/dist/esm/createLucideIcon.js
import { forwardRef as forwardRef2, createElement as createElement2 } from "react";

// node_modules/lucide-react/dist/esm/shared/src/utils.js
var toKebabCase = (string) => string.replace(/([a-z0-9])([A-Z])/g, "$1-$2").toLowerCase();
var mergeClasses = (...classes) => classes.filter((className, index, array) => {
  return Boolean(className) && className.trim() !== "" && array.indexOf(className) === index;
}).join(" ").trim();

// node_modules/lucide-react/dist/esm/Icon.js
import { forwardRef, createElement } from "react";

// node_modules/lucide-react/dist/esm/defaultAttributes.js
var defaultAttributes = {
  xmlns: "http://www.w3.org/2000/svg",
  width: 24,
  height: 24,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round",
  strokeLinejoin: "round"
};

// node_modules/lucide-react/dist/esm/Icon.js
var Icon = forwardRef(
  ({
    color = "currentColor",
    size = 24,
    strokeWidth = 2,
    absoluteStrokeWidth,
    className = "",
    children,
    iconNode,
    ...rest
  }, ref) => {
    return createElement(
      "svg",
      {
        ref,
        ...defaultAttributes,
        width: size,
        height: size,
        stroke: color,
        strokeWidth: absoluteStrokeWidth ? Number(strokeWidth) * 24 / Number(size) : strokeWidth,
        className: mergeClasses("lucide", className),
        ...rest
      },
      [
        ...iconNode.map(([tag, attrs]) => createElement(tag, attrs)),
        ...Array.isArray(children) ? children : [children]
      ]
    );
  }
);

// node_modules/lucide-react/dist/esm/createLucideIcon.js
var createLucideIcon = (iconName, iconNode) => {
  const Component = forwardRef2(
    ({ className, ...props }, ref) => createElement2(Icon, {
      ref,
      iconNode,
      className: mergeClasses(`lucide-${toKebabCase(iconName)}`, className),
      ...props
    })
  );
  Component.displayName = `${iconName}`;
  return Component;
};

// node_modules/lucide-react/dist/esm/icons/activity.js
var Activity = createLucideIcon("Activity", [
  [
    "path",
    {
      d: "M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2",
      key: "169zse"
    }
  ]
]);

// node_modules/lucide-react/dist/esm/icons/archive-restore.js
var ArchiveRestore = createLucideIcon("ArchiveRestore", [
  ["rect", { width: "20", height: "5", x: "2", y: "3", rx: "1", key: "1wp1u1" }],
  ["path", { d: "M4 8v11a2 2 0 0 0 2 2h2", key: "tvwodi" }],
  ["path", { d: "M20 8v11a2 2 0 0 1-2 2h-2", key: "1gkqxj" }],
  ["path", { d: "m9 15 3-3 3 3", key: "1pd0qc" }],
  ["path", { d: "M12 12v9", key: "192myk" }]
]);

// node_modules/lucide-react/dist/esm/icons/archive.js
var Archive = createLucideIcon("Archive", [
  ["rect", { width: "20", height: "5", x: "2", y: "3", rx: "1", key: "1wp1u1" }],
  ["path", { d: "M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8", key: "1s80jp" }],
  ["path", { d: "M10 12h4", key: "a56b0p" }]
]);

// node_modules/lucide-react/dist/esm/icons/arrow-left.js
var ArrowLeft = createLucideIcon("ArrowLeft", [
  ["path", { d: "m12 19-7-7 7-7", key: "1l729n" }],
  ["path", { d: "M19 12H5", key: "x3x0zl" }]
]);

// node_modules/lucide-react/dist/esm/icons/arrow-up-right.js
var ArrowUpRight = createLucideIcon("ArrowUpRight", [
  ["path", { d: "M7 7h10v10", key: "1tivn9" }],
  ["path", { d: "M7 17 17 7", key: "1vkiza" }]
]);

// node_modules/lucide-react/dist/esm/icons/arrow-up.js
var ArrowUp = createLucideIcon("ArrowUp", [
  ["path", { d: "m5 12 7-7 7 7", key: "hav0vg" }],
  ["path", { d: "M12 19V5", key: "x0mq9r" }]
]);

// node_modules/lucide-react/dist/esm/icons/book-open.js
var BookOpen = createLucideIcon("BookOpen", [
  ["path", { d: "M12 7v14", key: "1akyts" }],
  [
    "path",
    {
      d: "M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z",
      key: "ruj8y"
    }
  ]
]);

// node_modules/lucide-react/dist/esm/icons/boxes.js
var Boxes = createLucideIcon("Boxes", [
  [
    "path",
    {
      d: "M2.97 12.92A2 2 0 0 0 2 14.63v3.24a2 2 0 0 0 .97 1.71l3 1.8a2 2 0 0 0 2.06 0L12 19v-5.5l-5-3-4.03 2.42Z",
      key: "lc1i9w"
    }
  ],
  ["path", { d: "m7 16.5-4.74-2.85", key: "1o9zyk" }],
  ["path", { d: "m7 16.5 5-3", key: "va8pkn" }],
  ["path", { d: "M7 16.5v5.17", key: "jnp8gn" }],
  [
    "path",
    {
      d: "M12 13.5V19l3.97 2.38a2 2 0 0 0 2.06 0l3-1.8a2 2 0 0 0 .97-1.71v-3.24a2 2 0 0 0-.97-1.71L17 10.5l-5 3Z",
      key: "8zsnat"
    }
  ],
  ["path", { d: "m17 16.5-5-3", key: "8arw3v" }],
  ["path", { d: "m17 16.5 4.74-2.85", key: "8rfmw" }],
  ["path", { d: "M17 16.5v5.17", key: "k6z78m" }],
  [
    "path",
    {
      d: "M7.97 4.42A2 2 0 0 0 7 6.13v4.37l5 3 5-3V6.13a2 2 0 0 0-.97-1.71l-3-1.8a2 2 0 0 0-2.06 0l-3 1.8Z",
      key: "1xygjf"
    }
  ],
  ["path", { d: "M12 8 7.26 5.15", key: "1vbdud" }],
  ["path", { d: "m12 8 4.74-2.85", key: "3rx089" }],
  ["path", { d: "M12 13.5V8", key: "1io7kd" }]
]);

// node_modules/lucide-react/dist/esm/icons/braces.js
var Braces = createLucideIcon("Braces", [
  [
    "path",
    { d: "M8 3H7a2 2 0 0 0-2 2v5a2 2 0 0 1-2 2 2 2 0 0 1 2 2v5c0 1.1.9 2 2 2h1", key: "ezmyqa" }
  ],
  [
    "path",
    {
      d: "M16 21h1a2 2 0 0 0 2-2v-5c0-1.1.9-2 2-2a2 2 0 0 1-2-2V5a2 2 0 0 0-2-2h-1",
      key: "e1hn23"
    }
  ]
]);

// node_modules/lucide-react/dist/esm/icons/chart-no-axes-combined.js
var ChartNoAxesCombined = createLucideIcon("ChartNoAxesCombined", [
  ["path", { d: "M12 16v5", key: "zza2cw" }],
  ["path", { d: "M16 14v7", key: "1g90b9" }],
  ["path", { d: "M20 10v11", key: "1iqoj0" }],
  [
    "path",
    { d: "m22 3-8.646 8.646a.5.5 0 0 1-.708 0L9.354 8.354a.5.5 0 0 0-.707 0L2 15", key: "1fw8x9" }
  ],
  ["path", { d: "M4 18v3", key: "1yp0dc" }],
  ["path", { d: "M8 14v7", key: "n3cwzv" }]
]);

// node_modules/lucide-react/dist/esm/icons/check.js
var Check = createLucideIcon("Check", [["path", { d: "M20 6 9 17l-5-5", key: "1gmf2c" }]]);

// node_modules/lucide-react/dist/esm/icons/chevron-down.js
var ChevronDown = createLucideIcon("ChevronDown", [
  ["path", { d: "m6 9 6 6 6-6", key: "qrunsl" }]
]);

// node_modules/lucide-react/dist/esm/icons/circle-pause.js
var CirclePause = createLucideIcon("CirclePause", [
  ["circle", { cx: "12", cy: "12", r: "10", key: "1mglay" }],
  ["line", { x1: "10", x2: "10", y1: "15", y2: "9", key: "c1nkhi" }],
  ["line", { x1: "14", x2: "14", y1: "15", y2: "9", key: "h65svq" }]
]);

// node_modules/lucide-react/dist/esm/icons/clipboard-list.js
var ClipboardList = createLucideIcon("ClipboardList", [
  ["rect", { width: "8", height: "4", x: "8", y: "2", rx: "1", ry: "1", key: "tgr4d6" }],
  [
    "path",
    {
      d: "M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2",
      key: "116196"
    }
  ],
  ["path", { d: "M12 11h4", key: "1jrz19" }],
  ["path", { d: "M12 16h4", key: "n85exb" }],
  ["path", { d: "M8 11h.01", key: "1dfujw" }],
  ["path", { d: "M8 16h.01", key: "18s6g9" }]
]);

// node_modules/lucide-react/dist/esm/icons/cloud-upload.js
var CloudUpload = createLucideIcon("CloudUpload", [
  ["path", { d: "M12 13v8", key: "1l5pq0" }],
  ["path", { d: "M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242", key: "1pljnt" }],
  ["path", { d: "m8 17 4-4 4 4", key: "1quai1" }]
]);

// node_modules/lucide-react/dist/esm/icons/code-xml.js
var CodeXml = createLucideIcon("CodeXml", [
  ["path", { d: "m18 16 4-4-4-4", key: "1inbqp" }],
  ["path", { d: "m6 8-4 4 4 4", key: "15zrgr" }],
  ["path", { d: "m14.5 4-5 16", key: "e7oirm" }]
]);

// node_modules/lucide-react/dist/esm/icons/columns-2.js
var Columns2 = createLucideIcon("Columns2", [
  ["rect", { width: "18", height: "18", x: "3", y: "3", rx: "2", key: "afitv7" }],
  ["path", { d: "M12 3v18", key: "108xh3" }]
]);

// node_modules/lucide-react/dist/esm/icons/command.js
var Command = createLucideIcon("Command", [
  [
    "path",
    { d: "M15 6v12a3 3 0 1 0 3-3H6a3 3 0 1 0 3 3V6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3", key: "11bfej" }
  ]
]);

// node_modules/lucide-react/dist/esm/icons/copy.js
var Copy = createLucideIcon("Copy", [
  ["rect", { width: "14", height: "14", x: "8", y: "8", rx: "2", ry: "2", key: "17jyea" }],
  ["path", { d: "M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2", key: "zix9uf" }]
]);

// node_modules/lucide-react/dist/esm/icons/cpu.js
var Cpu = createLucideIcon("Cpu", [
  ["rect", { width: "16", height: "16", x: "4", y: "4", rx: "2", key: "14l7u7" }],
  ["rect", { width: "6", height: "6", x: "9", y: "9", rx: "1", key: "5aljv4" }],
  ["path", { d: "M15 2v2", key: "13l42r" }],
  ["path", { d: "M15 20v2", key: "15mkzm" }],
  ["path", { d: "M2 15h2", key: "1gxd5l" }],
  ["path", { d: "M2 9h2", key: "1bbxkp" }],
  ["path", { d: "M20 15h2", key: "19e6y8" }],
  ["path", { d: "M20 9h2", key: "19tzq7" }],
  ["path", { d: "M9 2v2", key: "165o2o" }],
  ["path", { d: "M9 20v2", key: "i2bqo8" }]
]);

// node_modules/lucide-react/dist/esm/icons/external-link.js
var ExternalLink = createLucideIcon("ExternalLink", [
  ["path", { d: "M15 3h6v6", key: "1q9fwt" }],
  ["path", { d: "M10 14 21 3", key: "gplh6r" }],
  ["path", { d: "M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6", key: "a6xqqp" }]
]);

// node_modules/lucide-react/dist/esm/icons/file-down.js
var FileDown = createLucideIcon("FileDown", [
  ["path", { d: "M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z", key: "1rqfz7" }],
  ["path", { d: "M14 2v4a2 2 0 0 0 2 2h4", key: "tnqrlb" }],
  ["path", { d: "M12 18v-6", key: "17g6i2" }],
  ["path", { d: "m9 15 3 3 3-3", key: "1npd3o" }]
]);

// node_modules/lucide-react/dist/esm/icons/file-pen-line.js
var FilePenLine = createLucideIcon("FilePenLine", [
  [
    "path",
    {
      d: "m18 5-2.414-2.414A2 2 0 0 0 14.172 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2",
      key: "142zxg"
    }
  ],
  [
    "path",
    {
      d: "M21.378 12.626a1 1 0 0 0-3.004-3.004l-4.01 4.012a2 2 0 0 0-.506.854l-.837 2.87a.5.5 0 0 0 .62.62l2.87-.837a2 2 0 0 0 .854-.506z",
      key: "2t3380"
    }
  ],
  ["path", { d: "M8 18h1", key: "13wk12" }]
]);

// node_modules/lucide-react/dist/esm/icons/file-text.js
var FileText = createLucideIcon("FileText", [
  ["path", { d: "M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z", key: "1rqfz7" }],
  ["path", { d: "M14 2v4a2 2 0 0 0 2 2h4", key: "tnqrlb" }],
  ["path", { d: "M10 9H8", key: "b1mrlr" }],
  ["path", { d: "M16 13H8", key: "t4e002" }],
  ["path", { d: "M16 17H8", key: "z1uh3a" }]
]);

// node_modules/lucide-react/dist/esm/icons/flask-conical.js
var FlaskConical = createLucideIcon("FlaskConical", [
  [
    "path",
    {
      d: "M14 2v6a2 2 0 0 0 .245.96l5.51 10.08A2 2 0 0 1 18 22H6a2 2 0 0 1-1.755-2.96l5.51-10.08A2 2 0 0 0 10 8V2",
      key: "18mbvz"
    }
  ],
  ["path", { d: "M6.453 15h11.094", key: "3shlmq" }],
  ["path", { d: "M8.5 2h7", key: "csnxdl" }]
]);

// node_modules/lucide-react/dist/esm/icons/folder-git-2.js
var FolderGit2 = createLucideIcon("FolderGit2", [
  [
    "path",
    {
      d: "M9 20H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H20a2 2 0 0 1 2 2v5",
      key: "1w6njk"
    }
  ],
  ["circle", { cx: "13", cy: "12", r: "2", key: "1j92g6" }],
  ["path", { d: "M18 19c-2.8 0-5-2.2-5-5v8", key: "pkpw2h" }],
  ["circle", { cx: "20", cy: "19", r: "2", key: "1obnsp" }]
]);

// node_modules/lucide-react/dist/esm/icons/folder-open.js
var FolderOpen = createLucideIcon("FolderOpen", [
  [
    "path",
    {
      d: "m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2",
      key: "usdka0"
    }
  ]
]);

// node_modules/lucide-react/dist/esm/icons/folder-search.js
var FolderSearch = createLucideIcon("FolderSearch", [
  [
    "path",
    {
      d: "M10.7 20H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H20a2 2 0 0 1 2 2v4.1",
      key: "1bw5m7"
    }
  ],
  ["path", { d: "m21 21-1.9-1.9", key: "1g2n9r" }],
  ["circle", { cx: "17", cy: "17", r: "3", key: "18b49y" }]
]);

// node_modules/lucide-react/dist/esm/icons/git-pull-request.js
var GitPullRequest = createLucideIcon("GitPullRequest", [
  ["circle", { cx: "18", cy: "18", r: "3", key: "1xkwt0" }],
  ["circle", { cx: "6", cy: "6", r: "3", key: "1lh9wr" }],
  ["path", { d: "M13 6h3a2 2 0 0 1 2 2v7", key: "1yeb86" }],
  ["line", { x1: "6", x2: "6", y1: "9", y2: "21", key: "rroup" }]
]);

// node_modules/lucide-react/dist/esm/icons/hard-drive.js
var HardDrive = createLucideIcon("HardDrive", [
  ["line", { x1: "22", x2: "2", y1: "12", y2: "12", key: "1y58io" }],
  [
    "path",
    {
      d: "M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z",
      key: "oot6mr"
    }
  ],
  ["line", { x1: "6", x2: "6.01", y1: "16", y2: "16", key: "sgf278" }],
  ["line", { x1: "10", x2: "10.01", y1: "16", y2: "16", key: "1l4acy" }]
]);

// node_modules/lucide-react/dist/esm/icons/history.js
var History = createLucideIcon("History", [
  ["path", { d: "M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8", key: "1357e3" }],
  ["path", { d: "M3 3v5h5", key: "1xhq8a" }],
  ["path", { d: "M12 7v5l4 2", key: "1fdv2h" }]
]);

// node_modules/lucide-react/dist/esm/icons/keyboard.js
var Keyboard = createLucideIcon("Keyboard", [
  ["path", { d: "M10 8h.01", key: "1r9ogq" }],
  ["path", { d: "M12 12h.01", key: "1mp3jc" }],
  ["path", { d: "M14 8h.01", key: "1primd" }],
  ["path", { d: "M16 12h.01", key: "1l6xoz" }],
  ["path", { d: "M18 8h.01", key: "emo2bl" }],
  ["path", { d: "M6 8h.01", key: "x9i8wu" }],
  ["path", { d: "M7 16h10", key: "wp8him" }],
  ["path", { d: "M8 12h.01", key: "czm47f" }],
  ["rect", { width: "20", height: "16", x: "2", y: "4", rx: "2", key: "18n3k1" }]
]);

// node_modules/lucide-react/dist/esm/icons/layers.js
var Layers = createLucideIcon("Layers", [
  [
    "path",
    {
      d: "M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z",
      key: "zw3jo"
    }
  ],
  [
    "path",
    {
      d: "M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12",
      key: "1wduqc"
    }
  ],
  [
    "path",
    {
      d: "M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17",
      key: "kqbvx6"
    }
  ]
]);

// node_modules/lucide-react/dist/esm/icons/layout-dashboard.js
var LayoutDashboard = createLucideIcon("LayoutDashboard", [
  ["rect", { width: "7", height: "9", x: "3", y: "3", rx: "1", key: "10lvy0" }],
  ["rect", { width: "7", height: "5", x: "14", y: "3", rx: "1", key: "16une8" }],
  ["rect", { width: "7", height: "9", x: "14", y: "12", rx: "1", key: "1hutg5" }],
  ["rect", { width: "7", height: "5", x: "3", y: "16", rx: "1", key: "ldoo1y" }]
]);

// node_modules/lucide-react/dist/esm/icons/list-checks.js
var ListChecks = createLucideIcon("ListChecks", [
  ["path", { d: "m3 17 2 2 4-4", key: "1jhpwq" }],
  ["path", { d: "m3 7 2 2 4-4", key: "1obspn" }],
  ["path", { d: "M13 6h8", key: "15sg57" }],
  ["path", { d: "M13 12h8", key: "h98zly" }],
  ["path", { d: "M13 18h8", key: "oe0vm4" }]
]);

// node_modules/lucide-react/dist/esm/icons/message-square.js
var MessageSquare = createLucideIcon("MessageSquare", [
  ["path", { d: "M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z", key: "1lielz" }]
]);

// node_modules/lucide-react/dist/esm/icons/messages-square.js
var MessagesSquare = createLucideIcon("MessagesSquare", [
  ["path", { d: "M14 9a2 2 0 0 1-2 2H6l-4 4V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2z", key: "p1xzt8" }],
  ["path", { d: "M18 9h2a2 2 0 0 1 2 2v11l-4-4h-6a2 2 0 0 1-2-2v-1", key: "1cx29u" }]
]);

// node_modules/lucide-react/dist/esm/icons/moon.js
var Moon = createLucideIcon("Moon", [
  ["path", { d: "M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z", key: "a7tn18" }]
]);

// node_modules/lucide-react/dist/esm/icons/panel-right-close.js
var PanelRightClose = createLucideIcon("PanelRightClose", [
  ["rect", { width: "18", height: "18", x: "3", y: "3", rx: "2", key: "afitv7" }],
  ["path", { d: "M15 3v18", key: "14nvp0" }],
  ["path", { d: "m8 9 3 3-3 3", key: "12hl5m" }]
]);

// node_modules/lucide-react/dist/esm/icons/panel-right-open.js
var PanelRightOpen = createLucideIcon("PanelRightOpen", [
  ["rect", { width: "18", height: "18", x: "3", y: "3", rx: "2", key: "afitv7" }],
  ["path", { d: "M15 3v18", key: "14nvp0" }],
  ["path", { d: "m10 15-3-3 3-3", key: "1pgupc" }]
]);

// node_modules/lucide-react/dist/esm/icons/play.js
var Play = createLucideIcon("Play", [
  ["polygon", { points: "6 3 20 12 6 21 6 3", key: "1oa8hb" }]
]);

// node_modules/lucide-react/dist/esm/icons/plus.js
var Plus = createLucideIcon("Plus", [
  ["path", { d: "M5 12h14", key: "1ays0h" }],
  ["path", { d: "M12 5v14", key: "s699le" }]
]);

// node_modules/lucide-react/dist/esm/icons/refresh-cw.js
var RefreshCw = createLucideIcon("RefreshCw", [
  ["path", { d: "M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8", key: "v9h5vc" }],
  ["path", { d: "M21 3v5h-5", key: "1q7to0" }],
  ["path", { d: "M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16", key: "3uifl3" }],
  ["path", { d: "M8 16H3v5", key: "1cv678" }]
]);

// node_modules/lucide-react/dist/esm/icons/rotate-ccw.js
var RotateCcw = createLucideIcon("RotateCcw", [
  ["path", { d: "M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8", key: "1357e3" }],
  ["path", { d: "M3 3v5h5", key: "1xhq8a" }]
]);

// node_modules/lucide-react/dist/esm/icons/shield-check.js
var ShieldCheck = createLucideIcon("ShieldCheck", [
  [
    "path",
    {
      d: "M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z",
      key: "oel41y"
    }
  ],
  ["path", { d: "m9 12 2 2 4-4", key: "dzmm74" }]
]);

// node_modules/lucide-react/dist/esm/icons/slash.js
var Slash = createLucideIcon("Slash", [["path", { d: "M22 2 2 22", key: "y4kqgn" }]]);

// node_modules/lucide-react/dist/esm/icons/sliders-horizontal.js
var SlidersHorizontal = createLucideIcon("SlidersHorizontal", [
  ["line", { x1: "21", x2: "14", y1: "4", y2: "4", key: "obuewd" }],
  ["line", { x1: "10", x2: "3", y1: "4", y2: "4", key: "1q6298" }],
  ["line", { x1: "21", x2: "12", y1: "12", y2: "12", key: "1iu8h1" }],
  ["line", { x1: "8", x2: "3", y1: "12", y2: "12", key: "ntss68" }],
  ["line", { x1: "21", x2: "16", y1: "20", y2: "20", key: "14d8ph" }],
  ["line", { x1: "12", x2: "3", y1: "20", y2: "20", key: "m0wm8r" }],
  ["line", { x1: "14", x2: "14", y1: "2", y2: "6", key: "14e1ph" }],
  ["line", { x1: "8", x2: "8", y1: "10", y2: "14", key: "1i6ji0" }],
  ["line", { x1: "16", x2: "16", y1: "18", y2: "22", key: "1lctlv" }]
]);

// node_modules/lucide-react/dist/esm/icons/square.js
var Square = createLucideIcon("Square", [
  ["rect", { width: "18", height: "18", x: "3", y: "3", rx: "2", key: "afitv7" }]
]);

// node_modules/lucide-react/dist/esm/icons/sun.js
var Sun = createLucideIcon("Sun", [
  ["circle", { cx: "12", cy: "12", r: "4", key: "4exip2" }],
  ["path", { d: "M12 2v2", key: "tus03m" }],
  ["path", { d: "M12 20v2", key: "1lh1kg" }],
  ["path", { d: "m4.93 4.93 1.41 1.41", key: "149t6j" }],
  ["path", { d: "m17.66 17.66 1.41 1.41", key: "ptbguv" }],
  ["path", { d: "M2 12h2", key: "1t8f8n" }],
  ["path", { d: "M20 12h2", key: "1q8mjw" }],
  ["path", { d: "m6.34 17.66-1.41 1.41", key: "1m8zz5" }],
  ["path", { d: "m19.07 4.93-1.41 1.41", key: "1shlcs" }]
]);

// node_modules/lucide-react/dist/esm/icons/terminal.js
var Terminal = createLucideIcon("Terminal", [
  ["polyline", { points: "4 17 10 11 4 5", key: "akl6gq" }],
  ["line", { x1: "12", x2: "20", y1: "19", y2: "19", key: "q2wloq" }]
]);

// node_modules/lucide-react/dist/esm/icons/x.js
var X = createLucideIcon("X", [
  ["path", { d: "M18 6 6 18", key: "1bl5f8" }],
  ["path", { d: "m6 6 12 12", key: "d8bk6v" }]
]);

// src/App.tsx
import { useAppApi as useAppApi16 } from "@kirocrew/app-sdk";
import { Badge as Badge8, Btn as Btn9, Card as Card7, EmptyState as EmptyState7 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback3, useEffect as useEffect18, useRef as useRef18, useState as useState22 } from "react";

// src/api.ts
var API = "/apps/ai-research-bench/api";
async function awaitPipelineJob(api, initial, signal) {
  let result = initial;
  while (result.pending === true && typeof result.pipeline_job === "string") {
    await new Promise((resolve) => window.setTimeout(resolve, 2200));
    signal.throwIfAborted();
    result = await api.get(`${API}/fusion/pipeline/status?job=${encodeURIComponent(result.pipeline_job)}`);
  }
  signal.throwIfAborted();
  if (result.ok !== true) throw new Error(result.error || "The server did not confirm the operation.");
  return result;
}
var lifecycleLabels = {
  active: "Active",
  deprecated: "Deprecated",
  archive_requested: "Archive requested"
};
function campaignScore(value) {
  return typeof value === "number" && Number.isFinite(value) ? `${value.toFixed(1)}%` : "\u2014";
}
function fmtNum(val, digits = 1) {
  if (val == null || Number.isNaN(Number(val))) return "unknown";
  return Number(val).toFixed(digits);
}
function fmtPct(val, digits = 1) {
  if (val == null || Number.isNaN(Number(val))) return "unknown";
  const n = Number(val);
  const scaled = n <= 1 && n >= 0 ? n * 100 : n;
  return `${scaled.toFixed(digits)}%`;
}
function fmtBytes(bytes) {
  if (bytes == null || Number.isNaN(Number(bytes))) return "unknown";
  const b2 = Number(bytes);
  if (b2 >= 1e9) return `${(b2 / 1e9).toFixed(2)} GB`;
  if (b2 >= 1e6) return `${(b2 / 1e6).toFixed(1)} MB`;
  if (b2 >= 1e3) return `${(b2 / 1e3).toFixed(1)} KB`;
  return `${b2} B`;
}
function receiptTitle(receipt, fallback = "Evaluation") {
  const candidate = typeof receipt.candidate_id === "string" ? receipt.candidate_id : "";
  const model = typeof receipt.model_id === "string" ? receipt.model_id : "";
  if (candidate.includes("/") && model) return model;
  return candidate || model || (typeof receipt.run_id === "string" ? receipt.run_id : fallback);
}
function receiptVerdict(value) {
  if (value === "PASS") return "Passed gate";
  if (value === "REJECTED_UNDERPOWERED") return "Insufficient evidence";
  if (value === "QUARANTINED") return "Quarantined";
  return typeof value === "string" && value ? value.replace(/_/g, " ") : "Unknown";
}
function receiptTrack(value) {
  if (value === "agent_track") return "Agent track";
  if (value === "weight_track") return "Weight track";
  return "Track unknown";
}

// src/benderStyles.ts
var BENDER_CSS = `
.bb-root,
.bb-root *,
.bb-root *::before,
.bb-root *::after {
  box-sizing: border-box;
}
.bb-root {
  --bb-bg: #f7f6f2;
  --bb-card: #ffffff;
  --bb-surface: #eeede7;
  --bb-text: #242824;
  --bb-muted: #5c635a;
  --bb-border: rgba(36, 40, 36, 0.14);
  --bb-sage: #dce3d4;
  --bb-accent: #506344;
  --bb-accent-ink: #f7f6f2;
  --bb-info: #4a6785;
  --bb-warn: #99502f;
  --bb-code-bg: #20251f;
  --bb-code-ink: #f4f4e9;
  --bb-shadow: 0 12px 36px rgba(36, 40, 36, 0.14);
  --accent: var(--bb-accent);

  /* The App Kit reads host tokens. Scope its primitives to the workspace palette. */
  --bg: var(--bb-bg);
  --bg-elevated: var(--bb-card);
  --bg-accent: var(--bb-surface);
  --bg-hover: var(--bb-surface);
  --card: var(--bb-card);
  --card-fg: var(--bb-text);
  --card-hl: transparent;
  --text: var(--bb-text);
  --text-strong: var(--bb-text);
  --muted: var(--bb-muted);
  --muted-strong: var(--bb-muted);
  --border: var(--bb-border);
  --border-strong: var(--bb-accent);
  --ring: var(--bb-accent);
  --chrome: var(--bb-surface);
  --muted-fg: var(--bb-text);
  --accent-subtle: var(--bb-sage);
  --info: var(--bb-info);
  --info-text: var(--bb-info);
  --ok: var(--bb-accent);
  --warn: var(--bb-warn);
  --danger: var(--bb-warn);
  --danger-text: var(--bb-warn);
  --danger-subtle: var(--warn-subtle);
  --accent-fg: var(--bb-accent-ink);
  --accent-hover: var(--bb-accent);
  --accent-glow: transparent;
  --ok-text: var(--bb-accent);
  --ok-subtle: var(--bb-sage);
  --warn-text: var(--bb-warn);
  --warn-subtle: color-mix(in srgb, var(--bb-warn) 15%, var(--bb-card));
  color-scheme: light;

  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
  width: 100%;
  max-width: 100%;
  min-width: 0;
  padding: clamp(10px, 1.8vw, 20px);
  border-radius: 14px;
  background: var(--bb-bg);
  color: var(--bb-text);
  overflow-x: clip;
  font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
}
.bb-root[data-theme="night"] {
  color-scheme: dark;
  --bb-bg: #1c201c;
  --bb-card: #262c25;
  --bb-surface: #30362e;
  --bb-text: #f4f4e9;
  --bb-muted: #a6afa2;
  --bb-border: rgba(244, 244, 233, 0.14);
  --bb-sage: rgba(140, 168, 122, 0.2);
  --bb-accent: #bad1a8;
  --bb-accent-ink: #161a15;
  --bb-info: #8bb0d4;
  --bb-warn: #e08d67;
  --bb-code-bg: #141813;
  --bb-code-ink: #f4f4e9;
  --bb-shadow: 0 16px 44px rgba(0, 0, 0, 0.45);
}
/* The assistant adds its docked column while open. */
.bb-shell {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  width: 100%;
  max-width: 100%;
  min-width: 0;
}
.bb-main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
  width: 100%;
  min-width: 0;
  max-width: 100%;
}
.bb-tab-panel {
  min-width: 0;
  animation: bb-tab-enter 160ms cubic-bezier(0.22, 1, 0.36, 1);
}
@keyframes bb-tab-enter {
  from { opacity: 0.72; transform: translateY(3px); }
}
.bb-overview-state { margin-top: 8px; }
.bb-overview-state .bb-muted { font-size: 12px; }
.bb-receipt-reason { margin-top: 3px; font-size: 13px; }
.bb-overview-disclosure {
  min-width: 0;
  border: 1px solid var(--bb-border);
  border-radius: 12px;
  background: var(--bb-card);
}
.bb-overview-disclosure summary {
  padding: 13px 16px;
  cursor: pointer;
  font-weight: 600;
  min-height: 44px;
}
.bb-overview-disclosure summary span { margin-inline-start: 8px; font-size: 13px; color: var(--bb-muted); font-weight: 400; }
.bb-overview-disclosure summary:focus-visible { outline: 2px solid var(--bb-accent); outline-offset: 2px; border-radius: 10px; }
.bb-disclosure-content { min-width: 0; padding: 0 16px 16px; }
.bb-storage-heading { margin: 4px 0 0; font-size: 20px; font-weight: 650; }
.bb-storage-scope { margin: 4px 0 0; }
.bb-storage-feedback { padding: 10px 12px; background: var(--bb-bg); border: 1px solid var(--bb-border); border-radius: 8px; }
.bb-storage-path { margin-top: 3px; font-size: 12px; overflow-wrap: anywhere; }
.bb-storage-primary { min-height: 44px; padding: 7px 13px; background: var(--bb-accent); color: var(--bb-accent-ink); border: 1px solid var(--bb-accent); border-radius: 8px; font: inherit; cursor: pointer; }
.bb-storage-primary:disabled { opacity: 0.55; cursor: default; }
.bb-storage-primary:focus-visible, .bb-storage-feedback:focus-visible { outline: 2px solid var(--bb-accent); outline-offset: 2px; }
.bb-overview-receipts {
  display: grid;
  gap: 8px;
  list-style: none;
  margin: 8px 0 0;
  padding: 0;
}
.bb-overview-receipts li {
  padding: 8px 0;
  border-block-start: 1px solid var(--bb-border);
  overflow-wrap: anywhere;
}
.bb-root > *,
.bb-main > *,
.bb-stack > *,
.bb-split > *,
.bb-grid-2 > *,
.bb-grid-4 > *,
.bb-root [class*="card"] {
  min-width: 0;
  max-width: 100%;
}
.bb-serif {
  font-family: Georgia, 'Iowan Old Style', 'Times New Roman', serif;
  letter-spacing: -0.015em;
}
.bb-mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-variant-numeric: tabular-nums;
}
.bb-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  min-width: 0;
  max-width: 100%;
}
.bb-between {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-width: 0;
  max-width: 100%;
}
.bb-grid-4 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 160px), 1fr));
  gap: 12px;
  min-width: 0;
}
.bb-grid-2 {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
  gap: 14px;
  min-width: 0;
}
.bb-split {
  display: grid;
  grid-template-columns: minmax(250px, 330px) minmax(0, 1fr);
  gap: 14px;
  min-width: 0;
}
@media (max-width: 860px) {
  .bb-split {
    grid-template-columns: minmax(0, 1fr);
  }
}
.bb-muted {
  font-size: 12px;
  color: var(--bb-muted);
}
.bb-table-wrap {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  border: 1px solid var(--bb-border);
  border-radius: 10px;
  background: var(--bb-card);
}
.bb-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}
.bb-table th,
.bb-table td {
  padding: 8px 10px;
  text-align: left;
  border-bottom: 1px solid var(--bb-border);
  vertical-align: top;
}
.bb-table th {
  position: sticky;
  top: 0;
  z-index: 1;
  background: var(--bb-surface);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--bb-muted);
}
.bb-input,
.bb-select {
  min-width: 0;
  max-width: 100%;
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid var(--bb-border);
  background: var(--bb-card);
  color: var(--bb-text);
  font-size: 12.5px;
  overflow: hidden;
  text-overflow: ellipsis;
}
.bb-input {
  width: min(260px, 100%);
  flex: 1 1 160px;
}
@media (max-width: 768px) {
  .bb-input,
  .bb-select {
    font-size: 16px;
    min-height: 44px;
  }
}
.bb-pre {
  margin: 0;
  padding: 12px;
  border-radius: 10px;
  border: 1px solid var(--bb-border);
  background: var(--bb-code-bg);
  color: var(--bb-code-ink);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12px;
  line-height: 1.55;
  overflow: auto;
  max-width: 100%;
  max-height: 520px;
  white-space: pre-wrap;
  word-break: break-word;
}
.bb-list-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  width: 100%;
  min-width: 0;
  text-align: left;
  padding: 10px;
  border: none;
  border-bottom: 1px solid var(--bb-border);
  background: transparent;
  color: inherit;
  cursor: pointer;
}
.bb-list-item:hover {
  background: rgba(80, 99, 68, 0.08);
}
.bb-list-item.active {
  background: var(--bb-sage);
}
.bb-bar-track {
  width: 100%;
  height: 7px;
  border-radius: 999px;
  background: rgba(128, 128, 128, 0.2);
  overflow: hidden;
}
.bb-bar-fill {
  height: 100%;
  border-radius: 999px;
  background: var(--bb-accent);
}
.bb-stack {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 14px;
  min-width: 0;
  max-width: 100%;
}
.bb-link {
  color: var(--bb-info);
  font-size: 12px;
  font-weight: 600;
  text-decoration: none;
}
.bb-link:hover {
  text-decoration: underline;
}
.bb-status-grid {
  display: grid;
  gap: 9px;
  margin-top: 12px;
}
.bb-pipeline {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 120px), 1fr));
  gap: 8px;
  margin-top: 12px;
}
.bb-pipeline-stage,
.bb-notice {
  padding: 10px;
  border: 1px solid var(--bb-border);
  border-radius: 10px;
  background: var(--bb-surface);
  overflow-wrap: anywhere;
  min-width: 0;
}
.bb-pipeline-stage strong {
  display: block;
  margin-bottom: 5px;
}
.bb-warning {
  color: var(--bb-warn);
  font-weight: 600;
}
.bb-chip-rail,
.bb-preset-rail {
  display: flex;
  flex-wrap: nowrap;
  align-items: center;
  gap: 6px;
  min-width: 0;
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: none;
  padding-bottom: 2px;
}
.bb-chip-rail::-webkit-scrollbar,
.bb-preset-rail::-webkit-scrollbar {
  display: none;
}
.bb-chip {
  flex: 0 0 auto;
  border: 1px solid var(--bb-border);
  border-radius: 999px;
  padding: 6px 12px;
  background: var(--bb-card);
  color: var(--bb-text);
  cursor: pointer;
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
}
.bb-chip.active {
  background: var(--bb-accent);
  border-color: var(--bb-accent);
  color: var(--bb-accent-ink);
}
.bb-chip:focus-visible,
.bb-link:focus-visible,
.bb-list-item:focus-visible,
.bb-drawer-close:focus-visible,
.bb-send-btn:focus-visible {
  outline: 2px solid var(--bb-accent);
  outline-offset: 2px;
}
.bb-document-list {
  max-height: 540px;
  overflow-y: auto;
  margin-top: 8px;
}
.bb-pagination {
  margin-top: 10px;
}
.bb-memory {
  height: 14px;
  border-radius: 999px;
  overflow: hidden;
  background: rgba(128, 128, 128, 0.22);
  margin: 5px 0 8px;
}
.bb-memory-reading { margin-block: 12px; }
.bb-memory-fill {
  height: 100%;
  background: var(--bb-accent);
}
.bb-section-nav {
  display: flex;
  flex-wrap: wrap;
  width: fit-content;
  max-width: 100%;
  min-width: 0;
  gap: 3px;
  padding: 3px;
  border: 1px solid var(--bb-border);
  background: var(--bb-card);
  border-radius: 11px;
}
.bb-section-nav button {
  flex: 0 1 auto;
  padding: 6px 10px;
  min-height: 32px;
  color: var(--bb-muted);
  background: transparent;
  border: 1px solid transparent;
  border-radius: 8px;
  font: inherit;
  font-size: 12px;
  font-weight: 500;
  text-align: center;
  cursor: pointer;
}
.bb-section-nav button:hover { background: var(--bb-surface); color: var(--bb-text); }
.bb-section-nav button[aria-current], .bb-section-nav button[aria-pressed="true"] {
  color: var(--bb-text);
  background: var(--bb-sage);
  border-color: var(--bb-border);
}
.bb-section-nav button:focus-visible { outline: 2px solid var(--bb-accent); outline-offset: 1px; }
@media (max-width: 560px) {
  .bb-section-nav button { min-height: 44px; }
  .bb-overview-disclosure summary span { display: block; margin: 2px 0 0; }
}

/* Research Bench navigation and document surfaces */
.bb-root .bb-app-header, .bb-workspace-bar, .bb-reader-tools {
  display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;
}
.bb-app-header { padding:2px 0 14px; border-bottom:1px solid var(--bb-border); }
.bb-brand, .bb-app-mark, .bb-tool, .bb-chip, .bb-file-meta, .bb-campaign-trigger, .bb-campaign-title {
  display:inline-flex; align-items:center; gap:7px;
}
.bb-brand { gap:12px; }
.bb-brand h1 { margin:0; color:var(--bb-text); font:normal clamp(23px, 2.3vw, 33px)/1.15 Georgia, serif; letter-spacing:-.04em; }
.bb-app-mark { justify-content:center; width:38px; height:38px; border-radius:11px; background:var(--bb-sage); color:var(--bb-accent); }
.bb-tool, .bb-workspace-nav button, .bb-view-nav button {
  min-height:36px; border:1px solid transparent; border-radius:7px; padding:6px 10px;
  background:transparent; color:var(--bb-text); font:inherit; font-size:13px; font-weight:550; cursor:pointer;
}
.bb-tool { border-color:var(--bb-border); justify-content:center; }
.bb-icon-tool { padding:6px; width:36px; }
.bb-tool:hover, .bb-workspace-nav button:hover, .bb-view-nav button:hover { background:var(--bb-surface); }
.bb-primary-tool, .bb-primary-tool:hover { border-color:var(--bb-accent); color:var(--bb-accent-ink); background:var(--bb-accent); }
.bb-utility-group { display:inline-flex; align-items:center; gap:1px; border:1px solid var(--bb-border); border-radius:8px; padding:2px; }
.bb-utility-group .bb-tool { min-height:30px; border:0; border-radius:5px; }
.bb-utility-group .bb-icon-tool { width:32px; }
.bb-utility-group .bb-tool[aria-expanded="true"] { background:var(--bb-sage); color:var(--bb-accent); }
.bb-tool:disabled, .bb-chip:disabled { opacity:.6; cursor:default; }
.bb-root :where(button, summary, select, input, a):focus-visible { outline:2px solid var(--bb-accent); outline-offset:2px; }
.bb-workspace-bar { border-bottom:1px solid var(--bb-border); padding-bottom:9px; gap:8px; }
.bb-workspace-nav, .bb-view-nav { display:flex; align-items:center; flex-wrap:wrap; gap:4px; }
.bb-workspace-nav button { display:flex; align-items:center; justify-content:center; gap:7px; }
.bb-workspace-nav button[aria-current] { color:var(--bb-accent); background:var(--bb-sage); }
.bb-view-nav { gap:2px; }
.bb-view-nav button { font-size:12px; color:var(--bb-muted); }
.bb-view-nav button[aria-current] { color:var(--bb-text); text-decoration:underline; text-decoration-color:var(--bb-accent); text-underline-offset:5px; }
.bb-operator-grid > div { align-self:stretch; }
.bb-operator-grid .bb-between { align-items:flex-start; }
.bb-main :is(.card-glow,.stat-accent) { background:var(--bb-card); color:var(--bb-text); border-color:var(--bb-border); border-radius:12px; transition-property:box-shadow, transform; }
.bb-main :is(.card-glow,.stat-accent).animate-rise { animation:none; }
.bb-main .card-glow { padding:clamp(14px,1.3vw,20px); margin-block-end:0; }
.bb-checkpoint { margin-top:8px; color:var(--bb-muted); font-size:12px; }
.bb-checkpoint summary { cursor:pointer; padding-block:4px; }
.bb-checkpoint p { margin:5px 0; overflow-wrap:anywhere; }
.bb-main :is(.card-glow,.stat-accent)::before { pointer-events:none; }
.bb-main .bb-feedback, .bb-manage { padding:12px 14px; border:1px solid var(--bb-border); border-radius:10px; background:var(--bb-card); overflow-wrap:anywhere; }
.bb-feedback[role="alert"] { border-inline-start:3px solid var(--bb-warn); }
.bb-feedback code { display:block; font-size:12px; margin-block-start:4px; }
.bb-feedback details { margin-top:6px; }
.bb-feedback summary { cursor:pointer; }
.bb-manage { display:flex; flex-wrap:wrap; align-items:center; gap:10px 20px; }
.bb-manage h3, .bb-manage p { margin:0; }
.bb-manage h3 { font-size:14px; }
.bb-manage p { font-size:13px; color:var(--bb-muted); flex:1 1 270px; }
.bb-file-meta { font-size:12px; margin-bottom:2px; }
.bb-library-empty { display:grid; justify-items:center; margin:30px 0; color:var(--bb-muted); }
.bb-reader-tools { padding-block:5px 12px; border-bottom:1px solid var(--bb-border); }
.bb-reader-tools .bb-select { min-height:32px; }
.bb-json-view { min-width:0; max-height:620px; overflow:auto; padding:12px; border-radius:9px; background:var(--bb-bg); border:1px solid var(--bb-border); }
.bb-json-heading { margin-bottom:6px; font-weight:600; }
.bb-json-entries { font:12px/1.6 ui-monospace, SFMono-Regular, Menlo, monospace; overflow-wrap:anywhere; }
.bb-json-entries .bb-json-entries { padding-left:12px; margin-left:6px; border-left:1px solid var(--bb-border); }
.bb-json-field, .bb-json-entries summary { padding:4px 3px; border-bottom:1px solid var(--bb-border); }
.bb-json-field { display:flex; align-items:baseline; flex-wrap:wrap; gap:3px 12px; }
.bb-json-field code { white-space:pre-wrap; color:var(--bb-text); }
.bb-json-key { color:var(--bb-accent); font-weight:600; }
.bb-json-entries summary { cursor:pointer; }
.bb-json-entries summary span + span { margin-left:10px; }
@container bench-main (max-width:660px) {
  .bb-header-tools { gap:6px; }
  .bb-utility-group .bb-tool { min-height:40px; }
  .bb-utility-group .bb-icon-tool { width:40px; }
  .bb-tool, .bb-view-nav button, .bb-workspace-nav button { min-height:44px; }
  .bb-workspace-nav { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); width:100%; }
  .bb-view-nav { padding-inline:2px; }
  .bb-workspace-nav button { flex-direction:column; gap:3px; padding:4px 2px; font-size:12px; }
}

@container bench-main (max-width:380px) {
  .bb-utility-group .bb-services-label { display:none; }
}

/* Editorial Markdown Reader */
.bb-md-surface {
  padding: 16px 18px;
  border-radius: 12px;
  border: 1px solid var(--bb-border);
  background: var(--bb-card);
  color: var(--bb-text);
  max-height: 620px;
  overflow-y: auto;
  overflow-x: hidden;
  line-height: 1.65;
  font-size: 14px;
  overflow-wrap: anywhere;
}
.bb-md-surface h1,
.bb-md-surface h2,
.bb-md-surface h3,
.bb-md-surface h4 {
  font-family: Georgia, 'Iowan Old Style', 'Times New Roman', serif;
  margin: 1.1em 0 0.45em;
  line-height: 1.25;
}
.bb-md-surface h1:first-child,
.bb-md-surface h2:first-child {
  margin-top: 0;
}
.bb-md-surface p {
  margin: 0 0 0.8em;
}
.bb-md-surface ul,
.bb-md-surface ol {
  margin: 0 0 0.85em;
  padding-left: 1.4em;
}
.bb-md-surface blockquote {
  margin: 0.7em 0;
  padding: 6px 12px;
  border-left: 3px solid var(--bb-accent);
  background: rgba(80, 99, 68, 0.08);
  border-radius: 0 8px 8px 0;
}
.bb-md-surface code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.88em;
  padding: 1px 5px;
  border-radius: 5px;
  background: rgba(128, 128, 128, 0.16);
}
.bb-md-code {
  margin: 0.8em 0;
  padding: 12px;
  border-radius: 10px;
  background: var(--bb-code-bg);
  color: var(--bb-code-ink);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 12px;
  line-height: 1.5;
  overflow-x: auto;
  max-width: 100%;
}
.bb-md-code code {
  background: transparent;
  padding: 0;
  font-size: inherit;
}
/* Fixed Slide-Over Harkness Drawer (zero layout reflow/clipping) */
.bb-path {
  overflow-wrap: anywhere;
  word-break: break-word;
  min-width: 0;
  max-width: 100%;
}
.bb-cli-drawer,
.bb-cli-drawer *,
.bb-cli-drawer *::before,
.bb-cli-drawer *::after {
  box-sizing: border-box;
}
.bb-cli-drawer {
  position: fixed;
  top: 12px;
  right: 16px;
  bottom: 12px;
  width: min(490px, calc(100vw - 32px));
  max-height: calc(100dvh - 24px);
  z-index: 9999;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto auto;
  gap: 8px;
  padding: 14px;
  border-radius: 16px;
  --hd-bg: var(--bb-bg);
  --hd-card: var(--bb-card);
  --hd-surface: var(--bb-surface);
  --hd-text: var(--bb-text);
  --hd-muted: var(--bb-muted);
  --hd-border: var(--bb-border);
  --hd-accent: var(--bb-accent);
  --hd-accent-ink: var(--bb-accent-ink);
  --hd-sage: var(--bb-sage);
  border: 1px solid var(--hd-border);
  background: var(--hd-bg);
  color: var(--hd-text);
  box-shadow: 0 18px 48px rgba(0, 0, 0, 0.52);
  min-width: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
  animation: bb-drawer-enter 280ms cubic-bezier(0.22, 1, 0.36, 1);
}
@keyframes bb-drawer-enter { from { opacity: 0.72; transform: translateX(12px); } }
.bb-drawer-header, .bb-drawer-composer { display: grid; gap: 6px; min-width: 0; }
.bb-drawer-composer { position: relative; }
.bb-drawer-composer form { display: flex; align-items: flex-end; gap: 8px; }
.bb-drawer-composer textarea {
  flex: 1 1 0;
  min-width: 0;
  min-height: 42px;
  max-height: 112px;
  padding: 10px;
  line-height: 1.4;
  resize: none;
  field-sizing: content;
  overflow-y: auto;
}
.bb-drawer-heading, .bb-drawer-session, .bb-drawer-actions, .bb-drawer-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  min-width: 0;
  gap: 6px 8px;
}
.bb-drawer-heading, .bb-drawer-footer { justify-content: space-between; }
.bb-drawer-session select { flex: 1 1 0; }
.bb-cli-drawer select {
  min-width: 0;
  max-width: 100%;
  min-height: 36px;
  padding: 4px 8px;
  border: 1px solid var(--hd-border);
  border-radius: 8px;
  background: var(--hd-card);
  color: var(--hd-text);
  font: inherit;
  font-size: 13px;
}
.bb-drawer-modes {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 5px;
}
.bb-drawer-modes .bb-chip { text-align: center; }
.bb-drawer-modes .bb-chip[aria-pressed="true"] {
  color: var(--hd-accent-ink);
  background: var(--hd-accent);
  border-color: var(--hd-accent);
}
.bb-drawer-settings {
  padding-inline: 8px;
  border: 1px solid var(--hd-border);
  border-radius: 8px;
  font-size: 13px;
}
.bb-drawer-settings summary { cursor: pointer; min-height: 36px; padding-block: 8px; }
.bb-drawer-settings summary span { margin-inline-start: 6px; color: var(--hd-muted); font-size: 12px; }
.bb-drawer-model-settings {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 8px;
  padding-bottom: 8px;
}
.bb-drawer-model-settings label { display: grid; gap: 3px; min-width: 0; }
.bb-drawer-model-settings label:first-child { grid-column: 1 / -1; }
.bb-drawer-empty {
  padding: 12px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--hd-muted);
}
.bb-drawer-empty strong { font-family: Georgia, serif; color: var(--hd-text); font-size: 19px; }
.bb-drawer-empty p { margin: 6px 0 12px; }
.bb-drawer-shortcuts { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.bb-drawer-caption, .bb-drawer-footer {
  color: var(--hd-muted);
  font-size: 12px;
  overflow-wrap: anywhere;
}
.bb-drawer-footer a { color: var(--hd-accent); text-decoration: underline; }
.bb-cli-drawer :where(button, textarea, select, a, summary):focus-visible {
  outline: 2px solid var(--hd-accent);
  outline-offset: 2px;
}
.bb-slash-menu {
  position: absolute;
  z-index: 1;
  bottom: calc(100% + 4px);
  width: 100%;
  display: grid;
  gap: 4px;
  max-height: 210px;
  overflow-y: auto;
  padding: 6px;
  border-radius: 10px;
  background: var(--hd-card);
  border: 1px solid var(--hd-border);
}
.bb-slash-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 7px 10px;
  border: none;
  border-radius: 7px;
  background: transparent;
  color: var(--hd-text);
  font-size: 12px;
  text-align: left;
  cursor: pointer;
}
.bb-slash-item:hover, .bb-slash-item[aria-selected="true"] {
  background: var(--hd-sage);
}
.bb-cli-drawer .bb-muted {
  color: var(--hd-muted);
}
.bb-cli-drawer .bb-chip {
  background: var(--hd-card);
  color: var(--hd-text);
  border-color: var(--hd-border);
}
.bb-cli-drawer .bb-input {
  background: var(--hd-card);
  color: var(--hd-text);
  border-color: var(--hd-border);
}
.bb-drawer-close,
.bb-send-btn {
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px solid var(--hd-border);
  background: var(--hd-card);
  color: var(--hd-text);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.bb-send-btn.primary {
  background: var(--hd-accent);
  border-color: var(--hd-accent);
  color: var(--hd-accent-ink);
}
.bb-send-btn:disabled,
.bb-drawer-close:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.bb-chat-feed {
  overflow-y: auto;
  display: grid;
  align-content: start;
  gap: 10px;
  padding: 10px;
  border-radius: 12px;
  background: var(--hd-surface);
  border: 1px solid var(--hd-border);
  min-height: 0;
}
.bb-msg {
  padding: 10px 12px;
  border-radius: 10px;
  font-size: 12.5px;
  line-height: 1.55;
  white-space: pre-wrap;
  word-break: break-word;
}
.bb-msg.user {
  justify-self: end;
  max-width: 88%;
  background: var(--hd-sage);
  color: var(--hd-text);
  border: 1px solid var(--hd-border);
}
.bb-msg.assistant {
  justify-self: stretch;
  background: var(--hd-card);
  color: var(--hd-text);
  border: 1px solid var(--hd-border);
}
.bb-msg-meta {
  font-size: 10.5px;
  color: var(--hd-muted);
  margin-bottom: 4px;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
}
@media (max-width: 768px) {
  .bb-cli-drawer {
    left: 0;
    right: 0;
    top: auto;
    bottom: 0;
    width: 100%;
    height: 82dvh;
    max-height: 82dvh;
    border-radius: 20px 20px 0 0;
    padding-bottom: calc(14px + env(safe-area-inset-bottom, 0px));
    animation-name: bb-drawer-rise;
  }
  .bb-drawer-close,
  .bb-send-btn,
  .bb-drawer-composer textarea,
  .bb-cli-drawer select,
  .bb-drawer-settings summary,
  .bb-chip {
    min-height: 44px;
  }
  .bb-hide-mobile {
    display: none !important;
  }
}
@keyframes bb-drawer-rise { from { opacity: 0.72; transform: translateY(12px); } }
@media (prefers-reduced-motion: reduce) {
  .bb-tab-panel, .bb-cli-drawer { animation: none; }
}
@media (min-width: 769px) {
  .bb-mobile-only {
    display: none !important;
  }
}
`;

// src/campaignStyles.ts
var CAMPAIGN_CSS = `
.bb-campaign { min-width: 0; display: grid; gap: 10px; }
.bb-campaign-heading { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.bb-campaign-picker { min-width: 0; flex: 1 1 400px; border: 1px solid var(--bb-border); background: var(--bb-card); border-radius: 12px; }
.bb-campaign-picker > summary { min-height: 52px; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 8px 14px; cursor: pointer; list-style: none; }
.bb-campaign-picker > summary::-webkit-details-marker { display: none; }
.bb-campaign-picker > summary:focus-visible, .bb-campaign-option:focus-visible, .bb-campaign-check:focus-within { outline: 2px solid var(--bb-accent); outline-offset: 1px; }
.bb-campaign-picker > summary > span { min-width: 0; }
.bb-campaign-label { display: block; color: var(--bb-muted); font-size: 11px; }
.bb-campaign-title { gap:12px; }
.bb-campaign-title > svg { color:var(--bb-accent); flex-shrink:0; }
.bb-campaign-picker strong, .bb-campaign-compare-card h3 { overflow-wrap: anywhere; }
.bb-campaign-trigger { font-size: 12px; font-weight: 600; color: var(--bb-accent); text-align: end; }
.bb-campaign-menu { padding: 10px 14px 14px; display: grid; gap: 10px; border-top: 1px solid var(--bb-border); }
.bb-campaign-group-title { margin:6px 0; font-size:12px; color:var(--bb-muted); }
.bb-campaign-menu .bb-input { max-width: 100%; }
.bb-campaign-choices { display: grid; gap: 4px; list-style: none; margin: 0; padding: 0; }
.bb-campaign-choices li { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 8px; }
.bb-campaign-option { width: 100%; min-height: 44px; display: grid; justify-items: start; gap: 2px; padding: 7px 9px; border: none; border-radius: 8px; background: transparent; color: var(--bb-text); font: inherit; text-align: start; cursor: pointer; }
.bb-campaign-option:hover, .bb-campaign-option[aria-current] { background: var(--bb-sage); }
.bb-campaign-option[disabled] { cursor: default; }
.bb-campaign-option span, .bb-campaign-check { font-size: 12px; }
.bb-campaign-check { display: flex; align-items: center; gap: 5px; min-height: 44px; padding: 0 5px; color: var(--bb-muted); }
.bb-campaign-check input { accent-color: var(--bb-accent); }
.bb-campaign-comparison { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); align-items: start; gap: 9px; }
.bb-campaign-compare-card { padding: 14px; border: 1px solid var(--bb-border); border-radius: 11px; background: var(--bb-card); }
.bb-campaign-compare-card h3 { margin: 0 0 8px; font-size: 15px; }
.bb-campaign-compare-card p { margin: 8px 0 0; overflow-wrap: anywhere; }
.bb-campaign-compare-card details { margin-top: 8px; }
.bb-campaign-compare-card summary { cursor: pointer; }
.bb-campaign-compare-card dl { display: grid; gap: 4px; }
.bb-campaign-compare-card dl > div { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 7px; }
.bb-campaign-compare-card dd { margin: 0; font-variant-numeric: tabular-nums; }
.bb-library-item { display: grid; grid-template-columns: minmax(0, 1fr); gap: 6px; }
.bb-library-item .bb-row { flex-wrap: wrap; }
.bb-library-item strong { overflow-wrap: anywhere; }
.bb-campaign-receipt-list { display: none; }
@media (max-width: 620px) {
  .bb-campaign-heading { display:flex; }
  .bb-campaign-picker { flex-basis:100%; }
  .bb-campaign-heading > button { justify-self: start; }
  .bb-campaign-receipt-table { display: none; }
  .bb-campaign-receipt-list { display: grid; gap: 9px; margin: 10px 0 0; padding: 0; list-style: none; }
  .bb-campaign-receipt-list > li { min-width: 0; padding: 10px; border: 1px solid var(--bb-border); border-radius: 9px; }
  .bb-campaign-receipt-list strong, .bb-campaign-receipt-list p { overflow-wrap: anywhere; }
}
`;

// src/components/CampaignSwitcher.tsx
import { useAppApi } from "@kirocrew/app-sdk";
import { Badge, Btn } from "@kirocrew/app-sdk/ui";
import { useEffect, useRef, useState } from "react";
import { jsx, jsxs } from "react/jsx-runtime";
var COMPARE_KEY = "arb_compare_campaigns";
var COMPARE_LIMIT = 4;
function readComparison() {
  try {
    const saved = JSON.parse(localStorage.getItem(COMPARE_KEY) || "[]");
    return Array.isArray(saved) ? [...new Set(saved.filter((item) => typeof item === "string"))].slice(0, COMPARE_LIMIT) : [];
  } catch {
    return [];
  }
}
function CampaignSwitcher({ active, projects, switching, disabled, onSelect, onLifecycle }) {
  const api = useAppApi();
  const apiRef = useRef(api);
  apiRef.current = api;
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState(readComparison);
  const [comparing, setComparing] = useState(false);
  const [retry, setRetry] = useState(0);
  const [manage, setManage] = useState(false);
  const [comparison, setComparison] = useState();
  const picker = useRef(null);
  const search = useRef(null);
  const summary = useRef(null);
  const activeCampaign = projects.find((project) => project.id === active);
  const selectedIds = selected.filter((id) => projects.some((project) => project.id === id));
  const comparisonQuery = new URLSearchParams(selectedIds.map((id) => ["project", id])).toString();
  const filter = query.trim().toLowerCase();
  const matches = projects.filter((project) => `${project.name} ${project.id}`.toLowerCase().includes(filter));
  const groups = [
    { label: "Current campaigns", projects: matches.filter((project) => !project.lifecycle_status || project.lifecycle_status === "active") },
    { label: "Campaign history", projects: matches.filter((project) => project.lifecycle_status && project.lifecycle_status !== "active") }
  ];
  useEffect(() => {
    if (!comparing || !comparisonQuery || selectedIds.length < 2) return;
    let alive = true;
    void apiRef.current.get(`${API}/projects/compare?${comparisonQuery}`).then(
      (result) => {
        if (alive) setComparison({ key: comparisonQuery, data: result.campaigns });
      },
      (err) => {
        if (alive) setComparison({ key: comparisonQuery, error: err instanceof Error ? err.message : String(err) });
      }
    );
    return () => {
      alive = false;
    };
  }, [comparing, comparisonQuery, selectedIds.length, retry]);
  function toggleComparison(id) {
    setSelected((current) => {
      const available = current.filter((value) => projects.some((project) => project.id === value));
      const next = available.includes(id) ? available.filter((value) => value !== id) : [...available, id].slice(0, COMPARE_LIMIT);
      try {
        localStorage.setItem(COMPARE_KEY, JSON.stringify(next));
      } catch {
      }
      return next;
    });
  }
  function closePicker() {
    if (picker.current) picker.current.open = false;
    summary.current?.focus();
  }
  return /* @__PURE__ */ jsxs("section", { className: "bb-campaign", "aria-label": "Campaign workspace", children: [
    /* @__PURE__ */ jsxs("div", { className: "bb-campaign-heading", children: [
      /* @__PURE__ */ jsxs("details", { ref: picker, className: "bb-campaign-picker", onToggle: (event) => {
        if (event.currentTarget.open) search.current?.focus();
      }, onKeyDown: (event) => {
        if (event.key === "Escape" && picker.current?.open) closePicker();
      }, children: [
        /* @__PURE__ */ jsxs("summary", { ref: summary, children: [
          /* @__PURE__ */ jsxs("span", { className: "bb-campaign-title", children: [
            /* @__PURE__ */ jsx(FolderOpen, { size: 22, strokeWidth: 1.6, "aria-hidden": "true" }),
            /* @__PURE__ */ jsxs("span", { children: [
              /* @__PURE__ */ jsx("span", { className: "bb-campaign-label", children: "Research campaign" }),
              /* @__PURE__ */ jsx("strong", { children: activeCampaign?.name || "Choose a campaign" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs("span", { className: "bb-campaign-trigger", children: [
            switching ? "Switching\u2026" : "Switch campaign",
            " ",
            /* @__PURE__ */ jsx(ChevronDown, { size: 15, "aria-hidden": "true" })
          ] })
        ] }),
        /* @__PURE__ */ jsxs("div", { className: "bb-campaign-menu", children: [
          /* @__PURE__ */ jsxs("div", { className: "bb-between", children: [
            /* @__PURE__ */ jsx("input", { ref: search, className: "bb-input", type: "search", placeholder: "Search campaigns\u2026", "aria-label": "Search campaigns", value: query, onChange: (event) => setQuery(event.target.value) }),
            /* @__PURE__ */ jsxs("span", { className: "bb-muted", children: [
              "Select a campaign to open it. Check up to ",
              COMPARE_LIMIT,
              " to compare."
            ] })
          ] }),
          matches.length ? groups.filter((group) => group.projects.length > 0).map((group) => /* @__PURE__ */ jsxs("section", { children: [
            groups[1].projects.length > 0 && /* @__PURE__ */ jsx("h3", { className: "bb-campaign-group-title", children: group.label }),
            /* @__PURE__ */ jsx("ul", { className: "bb-campaign-choices", "aria-label": group.label, children: group.projects.map((project) => /* @__PURE__ */ jsxs("li", { children: [
              /* @__PURE__ */ jsxs(
                "button",
                {
                  className: "bb-campaign-option",
                  type: "button",
                  "aria-current": active === project.id ? "true" : void 0,
                  disabled: disabled || active === project.id,
                  onClick: () => {
                    onSelect(project.id);
                    setQuery("");
                    closePicker();
                  },
                  children: [
                    /* @__PURE__ */ jsx("strong", { children: project.name }),
                    project.lifecycle_status && project.lifecycle_status !== "active" && /* @__PURE__ */ jsx("span", { children: lifecycleLabels[project.lifecycle_status] }),
                    /* @__PURE__ */ jsx("span", { className: "bb-muted", children: active === project.id ? "Current campaign" : `${project.scorecards_count} evaluation files` })
                  ]
                }
              ),
              /* @__PURE__ */ jsxs("label", { className: "bb-campaign-check", children: [
                /* @__PURE__ */ jsx(
                  "input",
                  {
                    type: "checkbox",
                    "aria-label": `Compare ${project.name}`,
                    value: project.id,
                    checked: selectedIds.includes(project.id),
                    disabled: selectedIds.length >= COMPARE_LIMIT && !selectedIds.includes(project.id),
                    onChange: () => toggleComparison(project.id)
                  }
                ),
                /* @__PURE__ */ jsx("span", { children: "Compare" })
              ] })
            ] }, project.id)) })
          ] }, group.label)) : /* @__PURE__ */ jsx("p", { className: "bb-muted", children: "No campaigns match your search." })
        ] })
      ] }),
      /* @__PURE__ */ jsxs(Btn, { onClick: () => {
        if (selectedIds.length < 2 && picker.current) {
          picker.current.open = true;
          search.current?.focus();
          return;
        }
        setComparing((value) => !value);
      }, children: [
        /* @__PURE__ */ jsx(Columns2, { size: 15, "aria-hidden": "true" }),
        comparing && selectedIds.length >= 2 ? "Hide comparison" : "Compare campaigns",
        selectedIds.length ? ` (${selectedIds.length})` : ""
      ] }),
      /* @__PURE__ */ jsxs("button", { type: "button", className: "bb-tool", disabled: !activeCampaign, "aria-expanded": manage, onClick: () => setManage((v2) => !v2), children: [
        /* @__PURE__ */ jsx(SlidersHorizontal, { size: 15, "aria-hidden": "true" }),
        "Manage"
      ] })
    ] }),
    activeCampaign?.lifecycle_status && activeCampaign.lifecycle_status !== "active" && !manage && /* @__PURE__ */ jsxs("p", { className: "bb-feedback", children: [
      lifecycleLabels[activeCampaign.lifecycle_status],
      " \xB7 Historical evidence is available."
    ] }),
    manage && activeCampaign && /* @__PURE__ */ jsxs("section", { className: "bb-manage", "aria-label": "Campaign lifecycle", children: [
      /* @__PURE__ */ jsxs("div", { children: [
        /* @__PURE__ */ jsx("h3", { children: activeCampaign.name }),
        /* @__PURE__ */ jsxs("span", { className: "bb-muted", children: [
          activeCampaign.lifecycle_status ? lifecycleLabels[activeCampaign.lifecycle_status] : "Lifecycle unavailable",
          activeCampaign.status_updated_at ? " \xB7 " + new Date(activeCampaign.status_updated_at).toLocaleString() : ""
        ] })
      ] }),
      /* @__PURE__ */ jsx("p", { children: "Deprecating or requesting an archive pauses new swarm launches. You can still read this campaign\u2019s files and restore its active status." }),
      /* @__PURE__ */ jsxs("div", { className: "bb-row", children: [
        activeCampaign.lifecycle_status !== "deprecated" && /* @__PURE__ */ jsxs(Btn, { disabled: disabled || !activeCampaign.lifecycle_status, onClick: () => onLifecycle("deprecated"), children: [
          /* @__PURE__ */ jsx(CirclePause, { size: 15, "aria-hidden": "true" }),
          "Deprecate"
        ] }),
        activeCampaign.lifecycle_status !== "archive_requested" && /* @__PURE__ */ jsxs(Btn, { disabled: disabled || !activeCampaign.lifecycle_status, onClick: () => onLifecycle("archive_requested"), children: [
          /* @__PURE__ */ jsx(Archive, { size: 15, "aria-hidden": "true" }),
          "Request archive"
        ] }),
        activeCampaign.lifecycle_status !== "active" && /* @__PURE__ */ jsxs(Btn, { disabled: disabled || !activeCampaign.lifecycle_status, onClick: () => onLifecycle("active"), children: [
          /* @__PURE__ */ jsx(ArchiveRestore, { size: 15, "aria-hidden": "true" }),
          "Restore active status"
        ] })
      ] })
    ] }),
    comparing && selectedIds.length >= 2 && /* @__PURE__ */ jsx("section", { className: "bb-campaign-comparison", "aria-label": "Campaign comparison", children: comparison?.key !== comparisonQuery ? /* @__PURE__ */ jsx("p", { role: "status", children: "Loading campaign comparison\u2026" }) : comparison.error ? /* @__PURE__ */ jsxs("div", { role: "alert", children: [
      comparison.error,
      " ",
      /* @__PURE__ */ jsx(Btn, { onClick: () => {
        setComparison(void 0);
        setRetry((value) => value + 1);
      }, children: "Retry comparison" })
    ] }) : (comparison.data ?? []).map(({ profile, comparison: scores }) => /* @__PURE__ */ jsxs("article", { className: "bb-campaign-compare-card", children: [
      /* @__PURE__ */ jsx("h3", { children: profile.name }),
      /* @__PURE__ */ jsxs("div", { className: "bb-row", children: [
        /* @__PURE__ */ jsxs(Badge, { variant: "muted", children: [
          profile.generation_count,
          " generations"
        ] }),
        /* @__PURE__ */ jsxs(Badge, { variant: "muted", children: [
          profile.scorecards_count,
          " evaluation files"
        ] })
      ] }),
      profile.model_ids.length > 0 && /* @__PURE__ */ jsx("p", { className: "bb-muted", children: profile.model_ids.join(" \xB7 ") }),
      scores.rows.length ? /* @__PURE__ */ jsxs("details", { children: [
        /* @__PURE__ */ jsxs("summary", { children: [
          "Scores (",
          scores.rows.length,
          ")"
        ] }),
        /* @__PURE__ */ jsx("dl", { children: scores.rows.map((row) => /* @__PURE__ */ jsxs("div", { children: [
          /* @__PURE__ */ jsx("dt", { children: row.suite }),
          /* @__PURE__ */ jsx("dd", { children: row.grade_note || `${campaignScore(row.base)} \u2192 ${campaignScore(row.champion)}` })
        ] }, row.suite)) }),
        /* @__PURE__ */ jsx("span", { className: "bb-muted", children: scores.source })
      ] }) : /* @__PURE__ */ jsx("p", { className: "bb-muted", children: "No comparison scores recorded." })
    ] }, profile.id)) })
  ] });
}

// src/components/AssistantDrawer.tsx
import { useEffect as useEffect6, useRef as useRef6, useState as useState9 } from "react";

// src/components/HarknessDrawer.tsx
import { useAppApi as useAppApi3 } from "@kirocrew/app-sdk";
import { useEffect as useEffect3, useId, useMemo, useRef as useRef3, useState as useState4 } from "react";

// src/components/MarkdownRenderer.tsx
import { Fragment, useState as useState2 } from "react";
import { jsx as jsx2, jsxs as jsxs2 } from "react/jsx-runtime";
function CodeBlock({ lang, code }) {
  const [copied, setCopied] = useState2(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1400);
    } catch {
    }
  }
  return /* @__PURE__ */ jsxs2("div", { style: { margin: "8px 0", borderRadius: 8, overflow: "hidden", border: "1px solid var(--hd-border, rgba(128,128,128,0.25))", background: "#141813" }, children: [
    /* @__PURE__ */ jsxs2("div", { style: { display: "flex", justifyContent: "space-between", alignItems: "center", padding: "4px 10px", fontSize: 10.5, color: "#a6afa2", background: "rgba(255,255,255,0.04)", fontFamily: "ui-monospace, monospace" }, children: [
      /* @__PURE__ */ jsx2("span", { children: lang || "text" }),
      /* @__PURE__ */ jsx2("button", { type: "button", onClick: () => void copy(), style: { background: "transparent", border: "none", color: "#dce3d4", cursor: "pointer", fontSize: 10.5 }, children: copied ? "Copied" : "Copy" })
    ] }),
    /* @__PURE__ */ jsx2("pre", { style: { margin: 0, padding: "8px 10px", overflowX: "auto", fontSize: 11.5, lineHeight: 1.45, color: "#f4f4e9", fontFamily: "ui-monospace, monospace" }, children: /* @__PURE__ */ jsx2("code", { children: code }) })
  ] });
}
function renderInline(text) {
  const tokens = [];
  const re2 = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\))/g;
  let last = 0;
  let k = 0;
  for (const m of text.matchAll(re2)) {
    const start = m.index ?? 0;
    if (start > last) tokens.push(text.slice(last, start));
    const raw = m[0];
    if (raw.startsWith("`")) {
      tokens.push(
        /* @__PURE__ */ jsx2("code", { style: { padding: "1px 4px", borderRadius: 4, background: "rgba(128,128,128,0.2)", fontFamily: "ui-monospace, monospace", fontSize: "0.9em" }, children: raw.slice(1, -1) }, k++)
      );
    } else if (raw.startsWith("**")) {
      tokens.push(/* @__PURE__ */ jsx2("strong", { children: raw.slice(2, -2) }, k++));
    } else if (raw.startsWith("*")) {
      tokens.push(/* @__PURE__ */ jsx2("em", { children: raw.slice(1, -1) }, k++));
    } else if (m[2] && m[3]) {
      tokens.push(
        /* @__PURE__ */ jsx2("a", { href: m[3], target: "_blank", rel: "noopener noreferrer", style: { color: "var(--hd-accent, #7f9e6b)", textDecoration: "underline" }, children: m[2] }, k++)
      );
    }
    last = start + raw.length;
  }
  if (last < text.length) tokens.push(text.slice(last));
  return tokens;
}
function MarkdownRenderer({ text }) {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  const blocks = [];
  let i = 0;
  let key = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i++;
      continue;
    }
    if (line.trim().startsWith("```")) {
      const lang = line.trim().slice(3).trim();
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      if (i < lines.length) i++;
      blocks.push(/* @__PURE__ */ jsx2(CodeBlock, { lang, code: codeLines.join("\n") }, key++));
      continue;
    }
    const hm = line.match(/^(#{1,4})\s+(.*)$/);
    if (hm) {
      const sz = hm[1].length === 1 ? 15 : hm[1].length === 2 ? 14 : 13;
      blocks.push(/* @__PURE__ */ jsx2("div", { style: { fontWeight: 700, fontSize: sz, margin: "6px 0 3px", fontFamily: "Georgia, serif" }, children: renderInline(hm[2]) }, key++));
      i++;
      continue;
    }
    if (/^\s*[-*+]\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*[-*+]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*+]\s+/, ""));
        i++;
      }
      blocks.push(/* @__PURE__ */ jsx2("ul", { style: { margin: "4px 0 6px", paddingLeft: 18 }, children: items.map((it, idx) => /* @__PURE__ */ jsx2("li", { children: renderInline(it) }, idx)) }, key++));
      continue;
    }
    blocks.push(
      /* @__PURE__ */ jsx2("div", { style: { marginBottom: 4 }, children: /* @__PURE__ */ jsx2(Fragment, { children: renderInline(line) }) }, key++)
    );
    i++;
  }
  return /* @__PURE__ */ jsx2("div", { style: { display: "grid", gap: 2, minWidth: 0 }, children: blocks });
}

// src/components/HarknessTerminal.tsx
import { useAppApi as useAppApi2 } from "@kirocrew/app-sdk";

// node_modules/@xterm/addon-fit/lib/addon-fit.mjs
var h = 2;
var _ = 1;
var o = class {
  activate(e) {
    this._terminal = e;
  }
  dispose() {
  }
  fit() {
    let e = this.proposeDimensions();
    if (!e || !this._terminal || isNaN(e.cols) || isNaN(e.rows)) return;
    let t = this._terminal._core;
    (this._terminal.rows !== e.rows || this._terminal.cols !== e.cols) && (t._renderService.clear(), this._terminal.resize(e.cols, e.rows));
  }
  proposeDimensions() {
    if (!this._terminal || !this._terminal.element || !this._terminal.element.parentElement) return;
    let t = this._terminal._core._renderService.dimensions;
    if (t.css.cell.width === 0 || t.css.cell.height === 0) return;
    let s15 = this._terminal.options.scrollback === 0 ? 0 : this._terminal.options.overviewRuler?.width || 14, r = window.getComputedStyle(this._terminal.element.parentElement), l = parseInt(r.getPropertyValue("height")), a = Math.max(0, parseInt(r.getPropertyValue("width"))), i = window.getComputedStyle(this._terminal.element), n = { top: parseInt(i.getPropertyValue("padding-top")), bottom: parseInt(i.getPropertyValue("padding-bottom")), right: parseInt(i.getPropertyValue("padding-right")), left: parseInt(i.getPropertyValue("padding-left")) }, m = n.top + n.bottom, d = n.right + n.left, c = l - m, p = a - d - s15;
    return { cols: Math.max(h, Math.floor(p / t.css.cell.width)), rows: Math.max(_, Math.floor(c / t.css.cell.height)) };
  }
};

// node_modules/@xterm/xterm/lib/xterm.mjs
var zs = Object.defineProperty;
var Rl = Object.getOwnPropertyDescriptor;
var Ll = (s15, t) => {
  for (var e in t) zs(s15, e, { get: t[e], enumerable: true });
};
var M = (s15, t, e, i) => {
  for (var r = i > 1 ? void 0 : i ? Rl(t, e) : t, n = s15.length - 1, o2; n >= 0; n--) (o2 = s15[n]) && (r = (i ? o2(t, e, r) : o2(r)) || r);
  return i && r && zs(t, e, r), r;
};
var S = (s15, t) => (e, i) => t(e, i, s15);
var Gs = "Terminal input";
var mi = { get: () => Gs, set: (s15) => Gs = s15 };
var $s = "Too much output to announce, navigate to rows manually to read";
var _i = { get: () => $s, set: (s15) => $s = s15 };
function Al(s15) {
  return s15.replace(/\r?\n/g, "\r");
}
function kl(s15, t) {
  return t ? "\x1B[200~" + s15 + "\x1B[201~" : s15;
}
function Vs(s15, t) {
  s15.clipboardData && s15.clipboardData.setData("text/plain", t.selectionText), s15.preventDefault();
}
function qs(s15, t, e, i) {
  if (s15.stopPropagation(), s15.clipboardData) {
    let r = s15.clipboardData.getData("text/plain");
    Cn(r, t, e, i);
  }
}
function Cn(s15, t, e, i) {
  s15 = Al(s15), s15 = kl(s15, e.decPrivateModes.bracketedPasteMode && i.rawOptions.ignoreBracketedPasteMode !== true), e.triggerDataEvent(s15, true), t.value = "";
}
function Mn(s15, t, e) {
  let i = e.getBoundingClientRect(), r = s15.clientX - i.left - 10, n = s15.clientY - i.top - 10;
  t.style.width = "20px", t.style.height = "20px", t.style.left = `${r}px`, t.style.top = `${n}px`, t.style.zIndex = "1000", t.focus();
}
function Pn(s15, t, e, i, r) {
  Mn(s15, t, e), r && i.rightClickSelect(s15), t.value = i.selectionText, t.select();
}
function Ce(s15) {
  return s15 > 65535 ? (s15 -= 65536, String.fromCharCode((s15 >> 10) + 55296) + String.fromCharCode(s15 % 1024 + 56320)) : String.fromCharCode(s15);
}
function It(s15, t = 0, e = s15.length) {
  let i = "";
  for (let r = t; r < e; ++r) {
    let n = s15[r];
    n > 65535 ? (n -= 65536, i += String.fromCharCode((n >> 10) + 55296) + String.fromCharCode(n % 1024 + 56320)) : i += String.fromCharCode(n);
  }
  return i;
}
var er = class {
  constructor() {
    this._interim = 0;
  }
  clear() {
    this._interim = 0;
  }
  decode(t, e) {
    let i = t.length;
    if (!i) return 0;
    let r = 0, n = 0;
    if (this._interim) {
      let o2 = t.charCodeAt(n++);
      56320 <= o2 && o2 <= 57343 ? e[r++] = (this._interim - 55296) * 1024 + o2 - 56320 + 65536 : (e[r++] = this._interim, e[r++] = o2), this._interim = 0;
    }
    for (let o2 = n; o2 < i; ++o2) {
      let l = t.charCodeAt(o2);
      if (55296 <= l && l <= 56319) {
        if (++o2 >= i) return this._interim = l, r;
        let a = t.charCodeAt(o2);
        56320 <= a && a <= 57343 ? e[r++] = (l - 55296) * 1024 + a - 56320 + 65536 : (e[r++] = l, e[r++] = a);
        continue;
      }
      l !== 65279 && (e[r++] = l);
    }
    return r;
  }
};
var tr = class {
  constructor() {
    this.interim = new Uint8Array(3);
  }
  clear() {
    this.interim.fill(0);
  }
  decode(t, e) {
    let i = t.length;
    if (!i) return 0;
    let r = 0, n, o2, l, a, u = 0, h2 = 0;
    if (this.interim[0]) {
      let _2 = false, p = this.interim[0];
      p &= (p & 224) === 192 ? 31 : (p & 240) === 224 ? 15 : 7;
      let m = 0, f;
      for (; (f = this.interim[++m] & 63) && m < 4; ) p <<= 6, p |= f;
      let A = (this.interim[0] & 224) === 192 ? 2 : (this.interim[0] & 240) === 224 ? 3 : 4, R = A - m;
      for (; h2 < R; ) {
        if (h2 >= i) return 0;
        if (f = t[h2++], (f & 192) !== 128) {
          h2--, _2 = true;
          break;
        } else this.interim[m++] = f, p <<= 6, p |= f & 63;
      }
      _2 || (A === 2 ? p < 128 ? h2-- : e[r++] = p : A === 3 ? p < 2048 || p >= 55296 && p <= 57343 || p === 65279 || (e[r++] = p) : p < 65536 || p > 1114111 || (e[r++] = p)), this.interim.fill(0);
    }
    let c = i - 4, d = h2;
    for (; d < i; ) {
      for (; d < c && !((n = t[d]) & 128) && !((o2 = t[d + 1]) & 128) && !((l = t[d + 2]) & 128) && !((a = t[d + 3]) & 128); ) e[r++] = n, e[r++] = o2, e[r++] = l, e[r++] = a, d += 4;
      if (n = t[d++], n < 128) e[r++] = n;
      else if ((n & 224) === 192) {
        if (d >= i) return this.interim[0] = n, r;
        if (o2 = t[d++], (o2 & 192) !== 128) {
          d--;
          continue;
        }
        if (u = (n & 31) << 6 | o2 & 63, u < 128) {
          d--;
          continue;
        }
        e[r++] = u;
      } else if ((n & 240) === 224) {
        if (d >= i) return this.interim[0] = n, r;
        if (o2 = t[d++], (o2 & 192) !== 128) {
          d--;
          continue;
        }
        if (d >= i) return this.interim[0] = n, this.interim[1] = o2, r;
        if (l = t[d++], (l & 192) !== 128) {
          d--;
          continue;
        }
        if (u = (n & 15) << 12 | (o2 & 63) << 6 | l & 63, u < 2048 || u >= 55296 && u <= 57343 || u === 65279) continue;
        e[r++] = u;
      } else if ((n & 248) === 240) {
        if (d >= i) return this.interim[0] = n, r;
        if (o2 = t[d++], (o2 & 192) !== 128) {
          d--;
          continue;
        }
        if (d >= i) return this.interim[0] = n, this.interim[1] = o2, r;
        if (l = t[d++], (l & 192) !== 128) {
          d--;
          continue;
        }
        if (d >= i) return this.interim[0] = n, this.interim[1] = o2, this.interim[2] = l, r;
        if (a = t[d++], (a & 192) !== 128) {
          d--;
          continue;
        }
        if (u = (n & 7) << 18 | (o2 & 63) << 12 | (l & 63) << 6 | a & 63, u < 65536 || u > 1114111) continue;
        e[r++] = u;
      }
    }
    return r;
  }
};
var ir = "";
var we = " ";
var De = class s {
  constructor() {
    this.fg = 0;
    this.bg = 0;
    this.extended = new rt();
  }
  static toColorRGB(t) {
    return [t >>> 16 & 255, t >>> 8 & 255, t & 255];
  }
  static fromColorRGB(t) {
    return (t[0] & 255) << 16 | (t[1] & 255) << 8 | t[2] & 255;
  }
  clone() {
    let t = new s();
    return t.fg = this.fg, t.bg = this.bg, t.extended = this.extended.clone(), t;
  }
  isInverse() {
    return this.fg & 67108864;
  }
  isBold() {
    return this.fg & 134217728;
  }
  isUnderline() {
    return this.hasExtendedAttrs() && this.extended.underlineStyle !== 0 ? 1 : this.fg & 268435456;
  }
  isBlink() {
    return this.fg & 536870912;
  }
  isInvisible() {
    return this.fg & 1073741824;
  }
  isItalic() {
    return this.bg & 67108864;
  }
  isDim() {
    return this.bg & 134217728;
  }
  isStrikethrough() {
    return this.fg & 2147483648;
  }
  isProtected() {
    return this.bg & 536870912;
  }
  isOverline() {
    return this.bg & 1073741824;
  }
  getFgColorMode() {
    return this.fg & 50331648;
  }
  getBgColorMode() {
    return this.bg & 50331648;
  }
  isFgRGB() {
    return (this.fg & 50331648) === 50331648;
  }
  isBgRGB() {
    return (this.bg & 50331648) === 50331648;
  }
  isFgPalette() {
    return (this.fg & 50331648) === 16777216 || (this.fg & 50331648) === 33554432;
  }
  isBgPalette() {
    return (this.bg & 50331648) === 16777216 || (this.bg & 50331648) === 33554432;
  }
  isFgDefault() {
    return (this.fg & 50331648) === 0;
  }
  isBgDefault() {
    return (this.bg & 50331648) === 0;
  }
  isAttributeDefault() {
    return this.fg === 0 && this.bg === 0;
  }
  getFgColor() {
    switch (this.fg & 50331648) {
      case 16777216:
      case 33554432:
        return this.fg & 255;
      case 50331648:
        return this.fg & 16777215;
      default:
        return -1;
    }
  }
  getBgColor() {
    switch (this.bg & 50331648) {
      case 16777216:
      case 33554432:
        return this.bg & 255;
      case 50331648:
        return this.bg & 16777215;
      default:
        return -1;
    }
  }
  hasExtendedAttrs() {
    return this.bg & 268435456;
  }
  updateExtended() {
    this.extended.isEmpty() ? this.bg &= -268435457 : this.bg |= 268435456;
  }
  getUnderlineColor() {
    if (this.bg & 268435456 && ~this.extended.underlineColor) switch (this.extended.underlineColor & 50331648) {
      case 16777216:
      case 33554432:
        return this.extended.underlineColor & 255;
      case 50331648:
        return this.extended.underlineColor & 16777215;
      default:
        return this.getFgColor();
    }
    return this.getFgColor();
  }
  getUnderlineColorMode() {
    return this.bg & 268435456 && ~this.extended.underlineColor ? this.extended.underlineColor & 50331648 : this.getFgColorMode();
  }
  isUnderlineColorRGB() {
    return this.bg & 268435456 && ~this.extended.underlineColor ? (this.extended.underlineColor & 50331648) === 50331648 : this.isFgRGB();
  }
  isUnderlineColorPalette() {
    return this.bg & 268435456 && ~this.extended.underlineColor ? (this.extended.underlineColor & 50331648) === 16777216 || (this.extended.underlineColor & 50331648) === 33554432 : this.isFgPalette();
  }
  isUnderlineColorDefault() {
    return this.bg & 268435456 && ~this.extended.underlineColor ? (this.extended.underlineColor & 50331648) === 0 : this.isFgDefault();
  }
  getUnderlineStyle() {
    return this.fg & 268435456 ? this.bg & 268435456 ? this.extended.underlineStyle : 1 : 0;
  }
  getUnderlineVariantOffset() {
    return this.extended.underlineVariantOffset;
  }
};
var rt = class s2 {
  constructor(t = 0, e = 0) {
    this._ext = 0;
    this._urlId = 0;
    this._ext = t, this._urlId = e;
  }
  get ext() {
    return this._urlId ? this._ext & -469762049 | this.underlineStyle << 26 : this._ext;
  }
  set ext(t) {
    this._ext = t;
  }
  get underlineStyle() {
    return this._urlId ? 5 : (this._ext & 469762048) >> 26;
  }
  set underlineStyle(t) {
    this._ext &= -469762049, this._ext |= t << 26 & 469762048;
  }
  get underlineColor() {
    return this._ext & 67108863;
  }
  set underlineColor(t) {
    this._ext &= -67108864, this._ext |= t & 67108863;
  }
  get urlId() {
    return this._urlId;
  }
  set urlId(t) {
    this._urlId = t;
  }
  get underlineVariantOffset() {
    let t = (this._ext & 3758096384) >> 29;
    return t < 0 ? t ^ 4294967288 : t;
  }
  set underlineVariantOffset(t) {
    this._ext &= 536870911, this._ext |= t << 29 & 3758096384;
  }
  clone() {
    return new s2(this._ext, this._urlId);
  }
  isEmpty() {
    return this.underlineStyle === 0 && this._urlId === 0;
  }
};
var q = class s3 extends De {
  constructor() {
    super(...arguments);
    this.content = 0;
    this.fg = 0;
    this.bg = 0;
    this.extended = new rt();
    this.combinedData = "";
  }
  static fromCharData(e) {
    let i = new s3();
    return i.setFromCharData(e), i;
  }
  isCombined() {
    return this.content & 2097152;
  }
  getWidth() {
    return this.content >> 22;
  }
  getChars() {
    return this.content & 2097152 ? this.combinedData : this.content & 2097151 ? Ce(this.content & 2097151) : "";
  }
  getCode() {
    return this.isCombined() ? this.combinedData.charCodeAt(this.combinedData.length - 1) : this.content & 2097151;
  }
  setFromCharData(e) {
    this.fg = e[0], this.bg = 0;
    let i = false;
    if (e[1].length > 2) i = true;
    else if (e[1].length === 2) {
      let r = e[1].charCodeAt(0);
      if (55296 <= r && r <= 56319) {
        let n = e[1].charCodeAt(1);
        56320 <= n && n <= 57343 ? this.content = (r - 55296) * 1024 + n - 56320 + 65536 | e[2] << 22 : i = true;
      } else i = true;
    } else this.content = e[1].charCodeAt(0) | e[2] << 22;
    i && (this.combinedData = e[1], this.content = 2097152 | e[2] << 22);
  }
  getAsCharData() {
    return [this.fg, this.getChars(), this.getWidth(), this.getCode()];
  }
};
var js = "di$target";
var Hn = "di$dependencies";
var Fn = /* @__PURE__ */ new Map();
function Xs(s15) {
  return s15[Hn] || [];
}
function ie(s15) {
  if (Fn.has(s15)) return Fn.get(s15);
  let t = function(e, i, r) {
    if (arguments.length !== 3) throw new Error("@IServiceName-decorator can only be used to decorate a parameter");
    Pl(t, e, r);
  };
  return t._id = s15, Fn.set(s15, t), t;
}
function Pl(s15, t, e) {
  t[js] === t ? t[Hn].push({ id: s15, index: e }) : (t[Hn] = [{ id: s15, index: e }], t[js] = t);
}
var F = ie("BufferService");
var rr = ie("CoreMouseService");
var ge = ie("CoreService");
var Zs = ie("CharsetService");
var xt = ie("InstantiationService");
var nr = ie("LogService");
var H = ie("OptionsService");
var sr = ie("OscLinkService");
var Js = ie("UnicodeService");
var Be = ie("DecorationService");
var wt = class {
  constructor(t, e, i) {
    this._bufferService = t;
    this._optionsService = e;
    this._oscLinkService = i;
  }
  provideLinks(t, e) {
    let i = this._bufferService.buffer.lines.get(t - 1);
    if (!i) {
      e(void 0);
      return;
    }
    let r = [], n = this._optionsService.rawOptions.linkHandler, o2 = new q(), l = i.getTrimmedLength(), a = -1, u = -1, h2 = false;
    for (let c = 0; c < l; c++) if (!(u === -1 && !i.hasContent(c))) {
      if (i.loadCell(c, o2), o2.hasExtendedAttrs() && o2.extended.urlId) if (u === -1) {
        u = c, a = o2.extended.urlId;
        continue;
      } else h2 = o2.extended.urlId !== a;
      else u !== -1 && (h2 = true);
      if (h2 || u !== -1 && c === l - 1) {
        let d = this._oscLinkService.getLinkData(a)?.uri;
        if (d) {
          let _2 = { start: { x: u + 1, y: t }, end: { x: c + (!h2 && c === l - 1 ? 1 : 0), y: t } }, p = false;
          if (!n?.allowNonHttpProtocols) try {
            let m = new URL(d);
            ["http:", "https:"].includes(m.protocol) || (p = true);
          } catch {
            p = true;
          }
          p || r.push({ text: d, range: _2, activate: (m, f) => n ? n.activate(m, f, _2) : Ol(m, f), hover: (m, f) => n?.hover?.(m, f, _2), leave: (m, f) => n?.leave?.(m, f, _2) });
        }
        h2 = false, o2.hasExtendedAttrs() && o2.extended.urlId ? (u = c, a = o2.extended.urlId) : (u = -1, a = -1);
      }
    }
    e(r);
  }
};
wt = M([S(0, F), S(1, H), S(2, sr)], wt);
function Ol(s15, t) {
  if (confirm(`Do you want to navigate to ${t}?

WARNING: This link could potentially be dangerous`)) {
    let i = window.open();
    if (i) {
      try {
        i.opener = null;
      } catch {
      }
      i.location.href = t;
    } else console.warn("Opening link blocked as opener could not be cleared");
  }
}
var nt = ie("CharSizeService");
var ae = ie("CoreBrowserService");
var Dt = ie("MouseService");
var ce = ie("RenderService");
var Qs = ie("SelectionService");
var or = ie("CharacterJoinerService");
var Re = ie("ThemeService");
var lr = ie("LinkProviderService");
var Wn = class {
  constructor() {
    this.listeners = [], this.unexpectedErrorHandler = function(t) {
      setTimeout(() => {
        throw t.stack ? ar.isErrorNoTelemetry(t) ? new ar(t.message + `

` + t.stack) : new Error(t.message + `

` + t.stack) : t;
      }, 0);
    };
  }
  addListener(t) {
    return this.listeners.push(t), () => {
      this._removeListener(t);
    };
  }
  emit(t) {
    this.listeners.forEach((e) => {
      e(t);
    });
  }
  _removeListener(t) {
    this.listeners.splice(this.listeners.indexOf(t), 1);
  }
  setUnexpectedErrorHandler(t) {
    this.unexpectedErrorHandler = t;
  }
  getUnexpectedErrorHandler() {
    return this.unexpectedErrorHandler;
  }
  onUnexpectedError(t) {
    this.unexpectedErrorHandler(t), this.emit(t);
  }
  onUnexpectedExternalError(t) {
    this.unexpectedErrorHandler(t);
  }
};
var Bl = new Wn();
function Lt(s15) {
  Nl(s15) || Bl.onUnexpectedError(s15);
}
var Un = "Canceled";
function Nl(s15) {
  return s15 instanceof bi ? true : s15 instanceof Error && s15.name === Un && s15.message === Un;
}
var bi = class extends Error {
  constructor() {
    super(Un), this.name = this.message;
  }
};
function eo(s15) {
  return s15 ? new Error(`Illegal argument: ${s15}`) : new Error("Illegal argument");
}
var ar = class s4 extends Error {
  constructor(t) {
    super(t), this.name = "CodeExpectedError";
  }
  static fromError(t) {
    if (t instanceof s4) return t;
    let e = new s4();
    return e.message = t.message, e.stack = t.stack, e;
  }
  static isErrorNoTelemetry(t) {
    return t.name === "CodeExpectedError";
  }
};
var Rt = class s5 extends Error {
  constructor(t) {
    super(t || "An unexpected bug occurred."), Object.setPrototypeOf(this, s5.prototype);
  }
};
function Fl(s15, t, e = 0, i = s15.length) {
  let r = e, n = i;
  for (; r < n; ) {
    let o2 = Math.floor((r + n) / 2);
    t(s15[o2]) ? r = o2 + 1 : n = o2;
  }
  return r - 1;
}
var cr = class cr2 {
  constructor(t) {
    this._array = t;
    this._findLastMonotonousLastIdx = 0;
  }
  findLastMonotonous(t) {
    if (cr2.assertInvariants) {
      if (this._prevFindLastPredicate) {
        for (let i of this._array) if (this._prevFindLastPredicate(i) && !t(i)) throw new Error("MonotonousArray: current predicate must be weaker than (or equal to) the previous predicate.");
      }
      this._prevFindLastPredicate = t;
    }
    let e = Fl(this._array, t, this._findLastMonotonousLastIdx);
    return this._findLastMonotonousLastIdx = e + 1, e === -1 ? void 0 : this._array[e];
  }
};
cr.assertInvariants = false;
function Se(s15, t = 0) {
  return s15[s15.length - (1 + t)];
}
var ro;
((l) => {
  function s15(a) {
    return a < 0;
  }
  l.isLessThan = s15;
  function t(a) {
    return a <= 0;
  }
  l.isLessThanOrEqual = t;
  function e(a) {
    return a > 0;
  }
  l.isGreaterThan = e;
  function i(a) {
    return a === 0;
  }
  l.isNeitherLessOrGreaterThan = i, l.greaterThan = 1, l.lessThan = -1, l.neitherLessOrGreaterThan = 0;
})(ro || (ro = {}));
function no(s15, t) {
  return (e, i) => t(s15(e), s15(i));
}
var so = (s15, t) => s15 - t;
var At = class At2 {
  constructor(t) {
    this.iterate = t;
  }
  forEach(t) {
    this.iterate((e) => (t(e), true));
  }
  toArray() {
    let t = [];
    return this.iterate((e) => (t.push(e), true)), t;
  }
  filter(t) {
    return new At2((e) => this.iterate((i) => t(i) ? e(i) : true));
  }
  map(t) {
    return new At2((e) => this.iterate((i) => e(t(i))));
  }
  some(t) {
    let e = false;
    return this.iterate((i) => (e = t(i), !e)), e;
  }
  findFirst(t) {
    let e;
    return this.iterate((i) => t(i) ? (e = i, false) : true), e;
  }
  findLast(t) {
    let e;
    return this.iterate((i) => (t(i) && (e = i), true)), e;
  }
  findLastMaxBy(t) {
    let e, i = true;
    return this.iterate((r) => ((i || ro.isGreaterThan(t(r, e))) && (i = false, e = r), true)), e;
  }
};
At.empty = new At((t) => {
});
function co(s15, t) {
  let e = /* @__PURE__ */ Object.create(null);
  for (let i of s15) {
    let r = t(i), n = e[r];
    n || (n = e[r] = []), n.push(i);
  }
  return e;
}
var lo;
var ao;
var oo = class {
  constructor(t, e) {
    this.toKey = e;
    this._map = /* @__PURE__ */ new Map();
    this[lo] = "SetWithKey";
    for (let i of t) this.add(i);
  }
  get size() {
    return this._map.size;
  }
  add(t) {
    let e = this.toKey(t);
    return this._map.set(e, t), this;
  }
  delete(t) {
    return this._map.delete(this.toKey(t));
  }
  has(t) {
    return this._map.has(this.toKey(t));
  }
  *entries() {
    for (let t of this._map.values()) yield [t, t];
  }
  keys() {
    return this.values();
  }
  *values() {
    for (let t of this._map.values()) yield t;
  }
  clear() {
    this._map.clear();
  }
  forEach(t, e) {
    this._map.forEach((i) => t.call(e, i, i, this));
  }
  [(ao = Symbol.iterator, lo = Symbol.toStringTag, ao)]() {
    return this.values();
  }
};
var ur = class {
  constructor() {
    this.map = /* @__PURE__ */ new Map();
  }
  add(t, e) {
    let i = this.map.get(t);
    i || (i = /* @__PURE__ */ new Set(), this.map.set(t, i)), i.add(e);
  }
  delete(t, e) {
    let i = this.map.get(t);
    i && (i.delete(e), i.size === 0 && this.map.delete(t));
  }
  forEach(t, e) {
    let i = this.map.get(t);
    i && i.forEach(e);
  }
  get(t) {
    let e = this.map.get(t);
    return e || /* @__PURE__ */ new Set();
  }
};
function Kn(s15, t) {
  let e = this, i = false, r;
  return function() {
    if (i) return r;
    if (i = true, t) try {
      r = s15.apply(e, arguments);
    } finally {
      t();
    }
    else r = s15.apply(e, arguments);
    return r;
  };
}
var zn;
((O) => {
  function s15(I) {
    return I && typeof I == "object" && typeof I[Symbol.iterator] == "function";
  }
  O.is = s15;
  let t = Object.freeze([]);
  function e() {
    return t;
  }
  O.empty = e;
  function* i(I) {
    yield I;
  }
  O.single = i;
  function r(I) {
    return s15(I) ? I : i(I);
  }
  O.wrap = r;
  function n(I) {
    return I || t;
  }
  O.from = n;
  function* o2(I) {
    for (let k = I.length - 1; k >= 0; k--) yield I[k];
  }
  O.reverse = o2;
  function l(I) {
    return !I || I[Symbol.iterator]().next().done === true;
  }
  O.isEmpty = l;
  function a(I) {
    return I[Symbol.iterator]().next().value;
  }
  O.first = a;
  function u(I, k) {
    let P = 0;
    for (let oe of I) if (k(oe, P++)) return true;
    return false;
  }
  O.some = u;
  function h2(I, k) {
    for (let P of I) if (k(P)) return P;
  }
  O.find = h2;
  function* c(I, k) {
    for (let P of I) k(P) && (yield P);
  }
  O.filter = c;
  function* d(I, k) {
    let P = 0;
    for (let oe of I) yield k(oe, P++);
  }
  O.map = d;
  function* _2(I, k) {
    let P = 0;
    for (let oe of I) yield* k(oe, P++);
  }
  O.flatMap = _2;
  function* p(...I) {
    for (let k of I) yield* k;
  }
  O.concat = p;
  function m(I, k, P) {
    let oe = P;
    for (let Me of I) oe = k(oe, Me);
    return oe;
  }
  O.reduce = m;
  function* f(I, k, P = I.length) {
    for (k < 0 && (k += I.length), P < 0 ? P += I.length : P > I.length && (P = I.length); k < P; k++) yield I[k];
  }
  O.slice = f;
  function A(I, k = Number.POSITIVE_INFINITY) {
    let P = [];
    if (k === 0) return [P, I];
    let oe = I[Symbol.iterator]();
    for (let Me = 0; Me < k; Me++) {
      let Pe = oe.next();
      if (Pe.done) return [P, O.empty()];
      P.push(Pe.value);
    }
    return [P, { [Symbol.iterator]() {
      return oe;
    } }];
  }
  O.consume = A;
  async function R(I) {
    let k = [];
    for await (let P of I) k.push(P);
    return Promise.resolve(k);
  }
  O.asyncToArray = R;
})(zn || (zn = {}));
var Wl = false;
var dt = null;
var hr = class hr2 {
  constructor() {
    this.livingDisposables = /* @__PURE__ */ new Map();
  }
  getDisposableData(t) {
    let e = this.livingDisposables.get(t);
    return e || (e = { parent: null, source: null, isSingleton: false, value: t, idx: hr2.idx++ }, this.livingDisposables.set(t, e)), e;
  }
  trackDisposable(t) {
    let e = this.getDisposableData(t);
    e.source || (e.source = new Error().stack);
  }
  setParent(t, e) {
    let i = this.getDisposableData(t);
    i.parent = e;
  }
  markAsDisposed(t) {
    this.livingDisposables.delete(t);
  }
  markAsSingleton(t) {
    this.getDisposableData(t).isSingleton = true;
  }
  getRootParent(t, e) {
    let i = e.get(t);
    if (i) return i;
    let r = t.parent ? this.getRootParent(this.getDisposableData(t.parent), e) : t;
    return e.set(t, r), r;
  }
  getTrackedDisposables() {
    let t = /* @__PURE__ */ new Map();
    return [...this.livingDisposables.entries()].filter(([, i]) => i.source !== null && !this.getRootParent(i, t).isSingleton).flatMap(([i]) => i);
  }
  computeLeakingDisposables(t = 10, e) {
    let i;
    if (e) i = e;
    else {
      let a = /* @__PURE__ */ new Map(), u = [...this.livingDisposables.values()].filter((c) => c.source !== null && !this.getRootParent(c, a).isSingleton);
      if (u.length === 0) return;
      let h2 = new Set(u.map((c) => c.value));
      if (i = u.filter((c) => !(c.parent && h2.has(c.parent))), i.length === 0) throw new Error("There are cyclic diposable chains!");
    }
    if (!i) return;
    function r(a) {
      function u(c, d) {
        for (; c.length > 0 && d.some((_2) => typeof _2 == "string" ? _2 === c[0] : c[0].match(_2)); ) c.shift();
      }
      let h2 = a.source.split(`
`).map((c) => c.trim().replace("at ", "")).filter((c) => c !== "");
      return u(h2, ["Error", /^trackDisposable \(.*\)$/, /^DisposableTracker.trackDisposable \(.*\)$/]), h2.reverse();
    }
    let n = new ur();
    for (let a of i) {
      let u = r(a);
      for (let h2 = 0; h2 <= u.length; h2++) n.add(u.slice(0, h2).join(`
`), a);
    }
    i.sort(no((a) => a.idx, so));
    let o2 = "", l = 0;
    for (let a of i.slice(0, t)) {
      l++;
      let u = r(a), h2 = [];
      for (let c = 0; c < u.length; c++) {
        let d = u[c];
        d = `(shared with ${n.get(u.slice(0, c + 1).join(`
`)).size}/${i.length} leaks) at ${d}`;
        let p = n.get(u.slice(0, c).join(`
`)), m = co([...p].map((f) => r(f)[c]), (f) => f);
        delete m[u[c]];
        for (let [f, A] of Object.entries(m)) h2.unshift(`    - stacktraces of ${A.length} other leaks continue with ${f}`);
        h2.unshift(d);
      }
      o2 += `


==================== Leaking disposable ${l}/${i.length}: ${a.value.constructor.name} ====================
${h2.join(`
`)}
============================================================

`;
    }
    return i.length > t && (o2 += `


... and ${i.length - t} more leaking disposables

`), { leaks: i, details: o2 };
  }
};
hr.idx = 0;
function Ul(s15) {
  dt = s15;
}
if (Wl) {
  let s15 = "__is_disposable_tracked__";
  Ul(new class {
    trackDisposable(t) {
      let e = new Error("Potentially leaked disposable").stack;
      setTimeout(() => {
        t[s15] || console.log(e);
      }, 3e3);
    }
    setParent(t, e) {
      if (t && t !== D.None) try {
        t[s15] = true;
      } catch {
      }
    }
    markAsDisposed(t) {
      if (t && t !== D.None) try {
        t[s15] = true;
      } catch {
      }
    }
    markAsSingleton(t) {
    }
  }());
}
function fr(s15) {
  return dt?.trackDisposable(s15), s15;
}
function pr(s15) {
  dt?.markAsDisposed(s15);
}
function vi(s15, t) {
  dt?.setParent(s15, t);
}
function Kl(s15, t) {
  if (dt) for (let e of s15) dt.setParent(e, t);
}
function Gn(s15) {
  return dt?.markAsSingleton(s15), s15;
}
function Ne(s15) {
  if (zn.is(s15)) {
    let t = [];
    for (let e of s15) if (e) try {
      e.dispose();
    } catch (i) {
      t.push(i);
    }
    if (t.length === 1) throw t[0];
    if (t.length > 1) throw new AggregateError(t, "Encountered errors while disposing of store");
    return Array.isArray(s15) ? [] : s15;
  } else if (s15) return s15.dispose(), s15;
}
function ho(...s15) {
  let t = C(() => Ne(s15));
  return Kl(s15, t), t;
}
function C(s15) {
  let t = fr({ dispose: Kn(() => {
    pr(t), s15();
  }) });
  return t;
}
var dr = class dr2 {
  constructor() {
    this._toDispose = /* @__PURE__ */ new Set();
    this._isDisposed = false;
    fr(this);
  }
  dispose() {
    this._isDisposed || (pr(this), this._isDisposed = true, this.clear());
  }
  get isDisposed() {
    return this._isDisposed;
  }
  clear() {
    if (this._toDispose.size !== 0) try {
      Ne(this._toDispose);
    } finally {
      this._toDispose.clear();
    }
  }
  add(t) {
    if (!t) return t;
    if (t === this) throw new Error("Cannot register a disposable on itself!");
    return vi(t, this), this._isDisposed ? dr2.DISABLE_DISPOSED_WARNING || console.warn(new Error("Trying to add a disposable to a DisposableStore that has already been disposed of. The added object will be leaked!").stack) : this._toDispose.add(t), t;
  }
  delete(t) {
    if (t) {
      if (t === this) throw new Error("Cannot dispose a disposable on itself!");
      this._toDispose.delete(t), t.dispose();
    }
  }
  deleteAndLeak(t) {
    t && this._toDispose.has(t) && (this._toDispose.delete(t), vi(t, null));
  }
};
dr.DISABLE_DISPOSED_WARNING = false;
var Ee = dr;
var D = class {
  constructor() {
    this._store = new Ee();
    fr(this), vi(this._store, this);
  }
  dispose() {
    pr(this), this._store.dispose();
  }
  _register(t) {
    if (t === this) throw new Error("Cannot register a disposable on itself!");
    return this._store.add(t);
  }
};
D.None = Object.freeze({ dispose() {
} });
var ye = class {
  constructor() {
    this._isDisposed = false;
    fr(this);
  }
  get value() {
    return this._isDisposed ? void 0 : this._value;
  }
  set value(t) {
    this._isDisposed || t === this._value || (this._value?.dispose(), t && vi(t, this), this._value = t);
  }
  clear() {
    this.value = void 0;
  }
  dispose() {
    this._isDisposed = true, pr(this), this._value?.dispose(), this._value = void 0;
  }
  clearAndLeak() {
    let t = this._value;
    return this._value = void 0, t && vi(t, null), t;
  }
};
var fe = typeof window == "object" ? window : globalThis;
var kt = class kt2 {
  constructor(t) {
    this.element = t, this.next = kt2.Undefined, this.prev = kt2.Undefined;
  }
};
kt.Undefined = new kt(void 0);
var G = kt;
var Ct = class {
  constructor() {
    this._first = G.Undefined;
    this._last = G.Undefined;
    this._size = 0;
  }
  get size() {
    return this._size;
  }
  isEmpty() {
    return this._first === G.Undefined;
  }
  clear() {
    let t = this._first;
    for (; t !== G.Undefined; ) {
      let e = t.next;
      t.prev = G.Undefined, t.next = G.Undefined, t = e;
    }
    this._first = G.Undefined, this._last = G.Undefined, this._size = 0;
  }
  unshift(t) {
    return this._insert(t, false);
  }
  push(t) {
    return this._insert(t, true);
  }
  _insert(t, e) {
    let i = new G(t);
    if (this._first === G.Undefined) this._first = i, this._last = i;
    else if (e) {
      let n = this._last;
      this._last = i, i.prev = n, n.next = i;
    } else {
      let n = this._first;
      this._first = i, i.next = n, n.prev = i;
    }
    this._size += 1;
    let r = false;
    return () => {
      r || (r = true, this._remove(i));
    };
  }
  shift() {
    if (this._first !== G.Undefined) {
      let t = this._first.element;
      return this._remove(this._first), t;
    }
  }
  pop() {
    if (this._last !== G.Undefined) {
      let t = this._last.element;
      return this._remove(this._last), t;
    }
  }
  _remove(t) {
    if (t.prev !== G.Undefined && t.next !== G.Undefined) {
      let e = t.prev;
      e.next = t.next, t.next.prev = e;
    } else t.prev === G.Undefined && t.next === G.Undefined ? (this._first = G.Undefined, this._last = G.Undefined) : t.next === G.Undefined ? (this._last = this._last.prev, this._last.next = G.Undefined) : t.prev === G.Undefined && (this._first = this._first.next, this._first.prev = G.Undefined);
    this._size -= 1;
  }
  *[Symbol.iterator]() {
    let t = this._first;
    for (; t !== G.Undefined; ) yield t.element, t = t.next;
  }
};
var zl = globalThis.performance && typeof globalThis.performance.now == "function";
var mr = class s6 {
  static create(t) {
    return new s6(t);
  }
  constructor(t) {
    this._now = zl && t === false ? Date.now : globalThis.performance.now.bind(globalThis.performance), this._startTime = this._now(), this._stopTime = -1;
  }
  stop() {
    this._stopTime = this._now();
  }
  reset() {
    this._startTime = this._now(), this._stopTime = -1;
  }
  elapsed() {
    return this._stopTime !== -1 ? this._stopTime - this._startTime : this._now() - this._startTime;
  }
};
var Gl = false;
var fo = false;
var $l = false;
var $;
((Qe) => {
  Qe.None = () => D.None;
  function t(y) {
    if ($l) {
      let { onDidAddListener: T } = y, g = gi.create(), w = 0;
      y.onDidAddListener = () => {
        ++w === 2 && (console.warn("snapshotted emitter LIKELY used public and SHOULD HAVE BEEN created with DisposableStore. snapshotted here"), g.print()), T?.();
      };
    }
  }
  function e(y, T) {
    return d(y, () => {
    }, 0, void 0, true, void 0, T);
  }
  Qe.defer = e;
  function i(y) {
    return (T, g = null, w) => {
      let E = false, x;
      return x = y((N) => {
        if (!E) return x ? x.dispose() : E = true, T.call(g, N);
      }, null, w), E && x.dispose(), x;
    };
  }
  Qe.once = i;
  function r(y, T, g) {
    return h2((w, E = null, x) => y((N) => w.call(E, T(N)), null, x), g);
  }
  Qe.map = r;
  function n(y, T, g) {
    return h2((w, E = null, x) => y((N) => {
      T(N), w.call(E, N);
    }, null, x), g);
  }
  Qe.forEach = n;
  function o2(y, T, g) {
    return h2((w, E = null, x) => y((N) => T(N) && w.call(E, N), null, x), g);
  }
  Qe.filter = o2;
  function l(y) {
    return y;
  }
  Qe.signal = l;
  function a(...y) {
    return (T, g = null, w) => {
      let E = ho(...y.map((x) => x((N) => T.call(g, N))));
      return c(E, w);
    };
  }
  Qe.any = a;
  function u(y, T, g, w) {
    let E = g;
    return r(y, (x) => (E = T(E, x), E), w);
  }
  Qe.reduce = u;
  function h2(y, T) {
    let g, w = { onWillAddFirstListener() {
      g = y(E.fire, E);
    }, onDidRemoveLastListener() {
      g?.dispose();
    } };
    T || t(w);
    let E = new v(w);
    return T?.add(E), E.event;
  }
  function c(y, T) {
    return T instanceof Array ? T.push(y) : T && T.add(y), y;
  }
  function d(y, T, g = 100, w = false, E = false, x, N) {
    let Z, te, Oe, ze = 0, le, et = { leakWarningThreshold: x, onWillAddFirstListener() {
      Z = y((ht) => {
        ze++, te = T(te, ht), w && !Oe && (me.fire(te), te = void 0), le = () => {
          let fi = te;
          te = void 0, Oe = void 0, (!w || ze > 1) && me.fire(fi), ze = 0;
        }, typeof g == "number" ? (clearTimeout(Oe), Oe = setTimeout(le, g)) : Oe === void 0 && (Oe = 0, queueMicrotask(le));
      });
    }, onWillRemoveListener() {
      E && ze > 0 && le?.();
    }, onDidRemoveLastListener() {
      le = void 0, Z.dispose();
    } };
    N || t(et);
    let me = new v(et);
    return N?.add(me), me.event;
  }
  Qe.debounce = d;
  function _2(y, T = 0, g) {
    return Qe.debounce(y, (w, E) => w ? (w.push(E), w) : [E], T, void 0, true, void 0, g);
  }
  Qe.accumulate = _2;
  function p(y, T = (w, E) => w === E, g) {
    let w = true, E;
    return o2(y, (x) => {
      let N = w || !T(x, E);
      return w = false, E = x, N;
    }, g);
  }
  Qe.latch = p;
  function m(y, T, g) {
    return [Qe.filter(y, T, g), Qe.filter(y, (w) => !T(w), g)];
  }
  Qe.split = m;
  function f(y, T = false, g = [], w) {
    let E = g.slice(), x = y((te) => {
      E ? E.push(te) : Z.fire(te);
    });
    w && w.add(x);
    let N = () => {
      E?.forEach((te) => Z.fire(te)), E = null;
    }, Z = new v({ onWillAddFirstListener() {
      x || (x = y((te) => Z.fire(te)), w && w.add(x));
    }, onDidAddFirstListener() {
      E && (T ? setTimeout(N) : N());
    }, onDidRemoveLastListener() {
      x && x.dispose(), x = null;
    } });
    return w && w.add(Z), Z.event;
  }
  Qe.buffer = f;
  function A(y, T) {
    return (w, E, x) => {
      let N = T(new O());
      return y(function(Z) {
        let te = N.evaluate(Z);
        te !== R && w.call(E, te);
      }, void 0, x);
    };
  }
  Qe.chain = A;
  let R = /* @__PURE__ */ Symbol("HaltChainable");
  class O {
    constructor() {
      this.steps = [];
    }
    map(T) {
      return this.steps.push(T), this;
    }
    forEach(T) {
      return this.steps.push((g) => (T(g), g)), this;
    }
    filter(T) {
      return this.steps.push((g) => T(g) ? g : R), this;
    }
    reduce(T, g) {
      let w = g;
      return this.steps.push((E) => (w = T(w, E), w)), this;
    }
    latch(T = (g, w) => g === w) {
      let g = true, w;
      return this.steps.push((E) => {
        let x = g || !T(E, w);
        return g = false, w = E, x ? E : R;
      }), this;
    }
    evaluate(T) {
      for (let g of this.steps) if (T = g(T), T === R) break;
      return T;
    }
  }
  function I(y, T, g = (w) => w) {
    let w = (...Z) => N.fire(g(...Z)), E = () => y.on(T, w), x = () => y.removeListener(T, w), N = new v({ onWillAddFirstListener: E, onDidRemoveLastListener: x });
    return N.event;
  }
  Qe.fromNodeEventEmitter = I;
  function k(y, T, g = (w) => w) {
    let w = (...Z) => N.fire(g(...Z)), E = () => y.addEventListener(T, w), x = () => y.removeEventListener(T, w), N = new v({ onWillAddFirstListener: E, onDidRemoveLastListener: x });
    return N.event;
  }
  Qe.fromDOMEventEmitter = k;
  function P(y) {
    return new Promise((T) => i(y)(T));
  }
  Qe.toPromise = P;
  function oe(y) {
    let T = new v();
    return y.then((g) => {
      T.fire(g);
    }, () => {
      T.fire(void 0);
    }).finally(() => {
      T.dispose();
    }), T.event;
  }
  Qe.fromPromise = oe;
  function Me(y, T) {
    return y((g) => T.fire(g));
  }
  Qe.forward = Me;
  function Pe(y, T, g) {
    return T(g), y((w) => T(w));
  }
  Qe.runAndSubscribe = Pe;
  class Ke {
    constructor(T, g) {
      this._observable = T;
      this._counter = 0;
      this._hasChanged = false;
      let w = { onWillAddFirstListener: () => {
        T.addObserver(this);
      }, onDidRemoveLastListener: () => {
        T.removeObserver(this);
      } };
      g || t(w), this.emitter = new v(w), g && g.add(this.emitter);
    }
    beginUpdate(T) {
      this._counter++;
    }
    handlePossibleChange(T) {
    }
    handleChange(T, g) {
      this._hasChanged = true;
    }
    endUpdate(T) {
      this._counter--, this._counter === 0 && (this._observable.reportChanges(), this._hasChanged && (this._hasChanged = false, this.emitter.fire(this._observable.get())));
    }
  }
  function di(y, T) {
    return new Ke(y, T).emitter.event;
  }
  Qe.fromObservable = di;
  function V(y) {
    return (T, g, w) => {
      let E = 0, x = false, N = { beginUpdate() {
        E++;
      }, endUpdate() {
        E--, E === 0 && (y.reportChanges(), x && (x = false, T.call(g)));
      }, handlePossibleChange() {
      }, handleChange() {
        x = true;
      } };
      y.addObserver(N), y.reportChanges();
      let Z = { dispose() {
        y.removeObserver(N);
      } };
      return w instanceof Ee ? w.add(Z) : Array.isArray(w) && w.push(Z), Z;
    };
  }
  Qe.fromObservableLight = V;
})($ || ($ = {}));
var Mt = class Mt2 {
  constructor(t) {
    this.listenerCount = 0;
    this.invocationCount = 0;
    this.elapsedOverall = 0;
    this.durations = [];
    this.name = `${t}_${Mt2._idPool++}`, Mt2.all.add(this);
  }
  start(t) {
    this._stopWatch = new mr(), this.listenerCount = t;
  }
  stop() {
    if (this._stopWatch) {
      let t = this._stopWatch.elapsed();
      this.durations.push(t), this.elapsedOverall += t, this.invocationCount += 1, this._stopWatch = void 0;
    }
  }
};
Mt.all = /* @__PURE__ */ new Set(), Mt._idPool = 0;
var $n = Mt;
var po = -1;
var br = class br2 {
  constructor(t, e, i = (br2._idPool++).toString(16).padStart(3, "0")) {
    this._errorHandler = t;
    this.threshold = e;
    this.name = i;
    this._warnCountdown = 0;
  }
  dispose() {
    this._stacks?.clear();
  }
  check(t, e) {
    let i = this.threshold;
    if (i <= 0 || e < i) return;
    this._stacks || (this._stacks = /* @__PURE__ */ new Map());
    let r = this._stacks.get(t.value) || 0;
    if (this._stacks.set(t.value, r + 1), this._warnCountdown -= 1, this._warnCountdown <= 0) {
      this._warnCountdown = i * 0.5;
      let [n, o2] = this.getMostFrequentStack(), l = `[${this.name}] potential listener LEAK detected, having ${e} listeners already. MOST frequent listener (${o2}):`;
      console.warn(l), console.warn(n);
      let a = new qn(l, n);
      this._errorHandler(a);
    }
    return () => {
      let n = this._stacks.get(t.value) || 0;
      this._stacks.set(t.value, n - 1);
    };
  }
  getMostFrequentStack() {
    if (!this._stacks) return;
    let t, e = 0;
    for (let [i, r] of this._stacks) (!t || e < r) && (t = [i, r], e = r);
    return t;
  }
};
br._idPool = 1;
var Vn = br;
var gi = class s7 {
  constructor(t) {
    this.value = t;
  }
  static create() {
    let t = new Error();
    return new s7(t.stack ?? "");
  }
  print() {
    console.warn(this.value.split(`
`).slice(2).join(`
`));
  }
};
var qn = class extends Error {
  constructor(t, e) {
    super(t), this.name = "ListenerLeakError", this.stack = e;
  }
};
var Yn = class extends Error {
  constructor(t, e) {
    super(t), this.name = "ListenerRefusalError", this.stack = e;
  }
};
var Vl = 0;
var Pt = class {
  constructor(t) {
    this.value = t;
    this.id = Vl++;
  }
};
var ql = 2;
var Yl = (s15, t) => {
  if (s15 instanceof Pt) t(s15);
  else for (let e = 0; e < s15.length; e++) {
    let i = s15[e];
    i && t(i);
  }
};
var _r;
if (Gl) {
  let s15 = [];
  setInterval(() => {
    s15.length !== 0 && (console.warn("[LEAKING LISTENERS] GC'ed these listeners that were NOT yet disposed:"), console.warn(s15.join(`
`)), s15.length = 0);
  }, 3e3), _r = new FinalizationRegistry((t) => {
    typeof t == "string" && s15.push(t);
  });
}
var v = class {
  constructor(t) {
    this._size = 0;
    this._options = t, this._leakageMon = po > 0 || this._options?.leakWarningThreshold ? new Vn(t?.onListenerError ?? Lt, this._options?.leakWarningThreshold ?? po) : void 0, this._perfMon = this._options?._profName ? new $n(this._options._profName) : void 0, this._deliveryQueue = this._options?.deliveryQueue;
  }
  dispose() {
    if (!this._disposed) {
      if (this._disposed = true, this._deliveryQueue?.current === this && this._deliveryQueue.reset(), this._listeners) {
        if (fo) {
          let t = this._listeners;
          queueMicrotask(() => {
            Yl(t, (e) => e.stack?.print());
          });
        }
        this._listeners = void 0, this._size = 0;
      }
      this._options?.onDidRemoveLastListener?.(), this._leakageMon?.dispose();
    }
  }
  get event() {
    return this._event ?? (this._event = (t, e, i) => {
      if (this._leakageMon && this._size > this._leakageMon.threshold ** 2) {
        let a = `[${this._leakageMon.name}] REFUSES to accept new listeners because it exceeded its threshold by far (${this._size} vs ${this._leakageMon.threshold})`;
        console.warn(a);
        let u = this._leakageMon.getMostFrequentStack() ?? ["UNKNOWN stack", -1], h2 = new Yn(`${a}. HINT: Stack shows most frequent listener (${u[1]}-times)`, u[0]);
        return (this._options?.onListenerError || Lt)(h2), D.None;
      }
      if (this._disposed) return D.None;
      e && (t = t.bind(e));
      let r = new Pt(t), n, o2;
      this._leakageMon && this._size >= Math.ceil(this._leakageMon.threshold * 0.2) && (r.stack = gi.create(), n = this._leakageMon.check(r.stack, this._size + 1)), fo && (r.stack = o2 ?? gi.create()), this._listeners ? this._listeners instanceof Pt ? (this._deliveryQueue ?? (this._deliveryQueue = new jn()), this._listeners = [this._listeners, r]) : this._listeners.push(r) : (this._options?.onWillAddFirstListener?.(this), this._listeners = r, this._options?.onDidAddFirstListener?.(this)), this._size++;
      let l = C(() => {
        _r?.unregister(l), n?.(), this._removeListener(r);
      });
      if (i instanceof Ee ? i.add(l) : Array.isArray(i) && i.push(l), _r) {
        let a = new Error().stack.split(`
`).slice(2, 3).join(`
`).trim(), u = /(file:|vscode-file:\/\/vscode-app)?(\/[^:]*:\d+:\d+)/.exec(a);
        _r.register(l, u?.[2] ?? a, l);
      }
      return l;
    }), this._event;
  }
  _removeListener(t) {
    if (this._options?.onWillRemoveListener?.(this), !this._listeners) return;
    if (this._size === 1) {
      this._listeners = void 0, this._options?.onDidRemoveLastListener?.(this), this._size = 0;
      return;
    }
    let e = this._listeners, i = e.indexOf(t);
    if (i === -1) throw console.log("disposed?", this._disposed), console.log("size?", this._size), console.log("arr?", JSON.stringify(this._listeners)), new Error("Attempted to dispose unknown listener");
    this._size--, e[i] = void 0;
    let r = this._deliveryQueue.current === this;
    if (this._size * ql <= e.length) {
      let n = 0;
      for (let o2 = 0; o2 < e.length; o2++) e[o2] ? e[n++] = e[o2] : r && (this._deliveryQueue.end--, n < this._deliveryQueue.i && this._deliveryQueue.i--);
      e.length = n;
    }
  }
  _deliver(t, e) {
    if (!t) return;
    let i = this._options?.onListenerError || Lt;
    if (!i) {
      t.value(e);
      return;
    }
    try {
      t.value(e);
    } catch (r) {
      i(r);
    }
  }
  _deliverQueue(t) {
    let e = t.current._listeners;
    for (; t.i < t.end; ) this._deliver(e[t.i++], t.value);
    t.reset();
  }
  fire(t) {
    if (this._deliveryQueue?.current && (this._deliverQueue(this._deliveryQueue), this._perfMon?.stop()), this._perfMon?.start(this._size), this._listeners) if (this._listeners instanceof Pt) this._deliver(this._listeners, t);
    else {
      let e = this._deliveryQueue;
      e.enqueue(this, t, this._listeners.length), this._deliverQueue(e);
    }
    this._perfMon?.stop();
  }
  hasListeners() {
    return this._size > 0;
  }
};
var jn = class {
  constructor() {
    this.i = -1;
    this.end = 0;
  }
  enqueue(t, e, i) {
    this.i = 0, this.end = i, this.current = t, this.value = e;
  }
  reset() {
    this.i = this.end, this.current = void 0, this.value = void 0;
  }
};
var gr = class gr2 {
  constructor() {
    this.mapWindowIdToZoomLevel = /* @__PURE__ */ new Map();
    this._onDidChangeZoomLevel = new v();
    this.onDidChangeZoomLevel = this._onDidChangeZoomLevel.event;
    this.mapWindowIdToZoomFactor = /* @__PURE__ */ new Map();
    this._onDidChangeFullscreen = new v();
    this.onDidChangeFullscreen = this._onDidChangeFullscreen.event;
    this.mapWindowIdToFullScreen = /* @__PURE__ */ new Map();
  }
  getZoomLevel(t) {
    return this.mapWindowIdToZoomLevel.get(this.getWindowId(t)) ?? 0;
  }
  setZoomLevel(t, e) {
    if (this.getZoomLevel(e) === t) return;
    let i = this.getWindowId(e);
    this.mapWindowIdToZoomLevel.set(i, t), this._onDidChangeZoomLevel.fire(i);
  }
  getZoomFactor(t) {
    return this.mapWindowIdToZoomFactor.get(this.getWindowId(t)) ?? 1;
  }
  setZoomFactor(t, e) {
    this.mapWindowIdToZoomFactor.set(this.getWindowId(e), t);
  }
  setFullscreen(t, e) {
    if (this.isFullscreen(e) === t) return;
    let i = this.getWindowId(e);
    this.mapWindowIdToFullScreen.set(i, t), this._onDidChangeFullscreen.fire(i);
  }
  isFullscreen(t) {
    return !!this.mapWindowIdToFullScreen.get(this.getWindowId(t));
  }
  getWindowId(t) {
    return t.vscodeWindowId;
  }
};
gr.INSTANCE = new gr();
var Si = gr;
function Xl(s15, t, e) {
  typeof t == "string" && (t = s15.matchMedia(t)), t.addEventListener("change", e);
}
var Eu = Si.INSTANCE.onDidChangeZoomLevel;
function mo(s15) {
  return Si.INSTANCE.getZoomFactor(s15);
}
var Tu = Si.INSTANCE.onDidChangeFullscreen;
var Ot = typeof navigator == "object" ? navigator.userAgent : "";
var Ei = Ot.indexOf("Firefox") >= 0;
var Bt = Ot.indexOf("AppleWebKit") >= 0;
var Ti = Ot.indexOf("Chrome") >= 0;
var Sr = !Ti && Ot.indexOf("Safari") >= 0;
var Iu = Ot.indexOf("Electron/") >= 0;
var yu = Ot.indexOf("Android") >= 0;
var vr = false;
if (typeof fe.matchMedia == "function") {
  let s15 = fe.matchMedia("(display-mode: standalone) or (display-mode: window-controls-overlay)"), t = fe.matchMedia("(display-mode: fullscreen)");
  vr = s15.matches, Xl(fe, s15, ({ matches: e }) => {
    vr && t.matches || (vr = e);
  });
}
function _o() {
  return vr;
}
var Nt = "en";
var yr = false;
var xr = false;
var Ii = false;
var Zl = false;
var vo = false;
var go = false;
var Jl = false;
var Ql = false;
var ea = false;
var ta = false;
var Tr;
var Ir = Nt;
var bo = Nt;
var ia;
var $e;
var Ve = globalThis;
var xe;
typeof Ve.vscode < "u" && typeof Ve.vscode.process < "u" ? xe = Ve.vscode.process : typeof process < "u" && typeof process?.versions?.node == "string" && (xe = process);
var So = typeof xe?.versions?.electron == "string";
var ra = So && xe?.type === "renderer";
if (typeof xe == "object") {
  yr = xe.platform === "win32", xr = xe.platform === "darwin", Ii = xe.platform === "linux", Zl = Ii && !!xe.env.SNAP && !!xe.env.SNAP_REVISION, Jl = So, ea = !!xe.env.CI || !!xe.env.BUILD_ARTIFACTSTAGINGDIRECTORY, Tr = Nt, Ir = Nt;
  let s15 = xe.env.VSCODE_NLS_CONFIG;
  if (s15) try {
    let t = JSON.parse(s15);
    Tr = t.userLocale, bo = t.osLocale, Ir = t.resolvedLanguage || Nt, ia = t.languagePack?.translationsConfigFile;
  } catch {
  }
  vo = true;
} else typeof navigator == "object" && !ra ? ($e = navigator.userAgent, yr = $e.indexOf("Windows") >= 0, xr = $e.indexOf("Macintosh") >= 0, Ql = ($e.indexOf("Macintosh") >= 0 || $e.indexOf("iPad") >= 0 || $e.indexOf("iPhone") >= 0) && !!navigator.maxTouchPoints && navigator.maxTouchPoints > 0, Ii = $e.indexOf("Linux") >= 0, ta = $e?.indexOf("Mobi") >= 0, go = true, Ir = globalThis._VSCODE_NLS_LANGUAGE || Nt, Tr = navigator.language.toLowerCase(), bo = Tr) : console.error("Unable to resolve platform.");
var Xn = 0;
xr ? Xn = 1 : yr ? Xn = 3 : Ii && (Xn = 2);
var wr = yr;
var Te = xr;
var Zn = Ii;
var Dr = vo;
var na = go && typeof Ve.importScripts == "function";
var xu = na ? Ve.origin : void 0;
var Fe = $e;
var st = Ir;
var sa;
((i) => {
  function s15() {
    return st;
  }
  i.value = s15;
  function t() {
    return st.length === 2 ? st === "en" : st.length >= 3 ? st[0] === "e" && st[1] === "n" && st[2] === "-" : false;
  }
  i.isDefaultVariant = t;
  function e() {
    return st === "en";
  }
  i.isDefault = e;
})(sa || (sa = {}));
var oa = typeof Ve.postMessage == "function" && !Ve.importScripts;
var Eo = (() => {
  if (oa) {
    let s15 = [];
    Ve.addEventListener("message", (e) => {
      if (e.data && e.data.vscodeScheduleAsyncWork) for (let i = 0, r = s15.length; i < r; i++) {
        let n = s15[i];
        if (n.id === e.data.vscodeScheduleAsyncWork) {
          s15.splice(i, 1), n.callback();
          return;
        }
      }
    });
    let t = 0;
    return (e) => {
      let i = ++t;
      s15.push({ id: i, callback: e }), Ve.postMessage({ vscodeScheduleAsyncWork: i }, "*");
    };
  }
  return (s15) => setTimeout(s15);
})();
var la = !!(Fe && Fe.indexOf("Chrome") >= 0);
var wu = !!(Fe && Fe.indexOf("Firefox") >= 0);
var Du = !!(!la && Fe && Fe.indexOf("Safari") >= 0);
var Ru = !!(Fe && Fe.indexOf("Edg/") >= 0);
var Lu = !!(Fe && Fe.indexOf("Android") >= 0);
var ot = typeof navigator == "object" ? navigator : {};
var aa = { clipboard: { writeText: Dr || document.queryCommandSupported && document.queryCommandSupported("copy") || !!(ot && ot.clipboard && ot.clipboard.writeText), readText: Dr || !!(ot && ot.clipboard && ot.clipboard.readText) }, keyboard: Dr || _o() ? 0 : ot.keyboard || Sr ? 1 : 2, touch: "ontouchstart" in fe || ot.maxTouchPoints > 0, pointerEvents: fe.PointerEvent && ("ontouchstart" in fe || navigator.maxTouchPoints > 0) };
var yi = class {
  constructor() {
    this._keyCodeToStr = [], this._strToKeyCode = /* @__PURE__ */ Object.create(null);
  }
  define(t, e) {
    this._keyCodeToStr[t] = e, this._strToKeyCode[e.toLowerCase()] = t;
  }
  keyCodeToStr(t) {
    return this._keyCodeToStr[t];
  }
  strToKeyCode(t) {
    return this._strToKeyCode[t.toLowerCase()] || 0;
  }
};
var Jn = new yi();
var To = new yi();
var Io = new yi();
var yo = new Array(230);
var Qn;
((o2) => {
  function s15(l) {
    return Jn.keyCodeToStr(l);
  }
  o2.toString = s15;
  function t(l) {
    return Jn.strToKeyCode(l);
  }
  o2.fromString = t;
  function e(l) {
    return To.keyCodeToStr(l);
  }
  o2.toUserSettingsUS = e;
  function i(l) {
    return Io.keyCodeToStr(l);
  }
  o2.toUserSettingsGeneral = i;
  function r(l) {
    return To.strToKeyCode(l) || Io.strToKeyCode(l);
  }
  o2.fromUserSettings = r;
  function n(l) {
    if (l >= 98 && l <= 113) return null;
    switch (l) {
      case 16:
        return "Up";
      case 18:
        return "Down";
      case 15:
        return "Left";
      case 17:
        return "Right";
    }
    return Jn.keyCodeToStr(l);
  }
  o2.toElectronAccelerator = n;
})(Qn || (Qn = {}));
var Rr = class s8 {
  constructor(t, e, i, r, n) {
    this.ctrlKey = t;
    this.shiftKey = e;
    this.altKey = i;
    this.metaKey = r;
    this.keyCode = n;
  }
  equals(t) {
    return t instanceof s8 && this.ctrlKey === t.ctrlKey && this.shiftKey === t.shiftKey && this.altKey === t.altKey && this.metaKey === t.metaKey && this.keyCode === t.keyCode;
  }
  getHashCode() {
    let t = this.ctrlKey ? "1" : "0", e = this.shiftKey ? "1" : "0", i = this.altKey ? "1" : "0", r = this.metaKey ? "1" : "0";
    return `K${t}${e}${i}${r}${this.keyCode}`;
  }
  isModifierKey() {
    return this.keyCode === 0 || this.keyCode === 5 || this.keyCode === 57 || this.keyCode === 6 || this.keyCode === 4;
  }
  toKeybinding() {
    return new es([this]);
  }
  isDuplicateModifierCase() {
    return this.ctrlKey && this.keyCode === 5 || this.shiftKey && this.keyCode === 4 || this.altKey && this.keyCode === 6 || this.metaKey && this.keyCode === 57;
  }
};
var es = class {
  constructor(t) {
    if (t.length === 0) throw eo("chords");
    this.chords = t;
  }
  getHashCode() {
    let t = "";
    for (let e = 0, i = this.chords.length; e < i; e++) e !== 0 && (t += ";"), t += this.chords[e].getHashCode();
    return t;
  }
  equals(t) {
    if (t === null || this.chords.length !== t.chords.length) return false;
    for (let e = 0; e < this.chords.length; e++) if (!this.chords[e].equals(t.chords[e])) return false;
    return true;
  }
};
function ca(s15) {
  if (s15.charCode) {
    let e = String.fromCharCode(s15.charCode).toUpperCase();
    return Qn.fromString(e);
  }
  let t = s15.keyCode;
  if (t === 3) return 7;
  if (Ei) switch (t) {
    case 59:
      return 85;
    case 60:
      if (Zn) return 97;
      break;
    case 61:
      return 86;
    case 107:
      return 109;
    case 109:
      return 111;
    case 173:
      return 88;
    case 224:
      if (Te) return 57;
      break;
  }
  else if (Bt) {
    if (Te && t === 93) return 57;
    if (!Te && t === 92) return 57;
  }
  return yo[t] || 0;
}
var ua = Te ? 256 : 2048;
var ha = 512;
var da = 1024;
var fa = Te ? 2048 : 256;
var ft = class {
  constructor(t) {
    this._standardKeyboardEventBrand = true;
    let e = t;
    this.browserEvent = e, this.target = e.target, this.ctrlKey = e.ctrlKey, this.shiftKey = e.shiftKey, this.altKey = e.altKey, this.metaKey = e.metaKey, this.altGraphKey = e.getModifierState?.("AltGraph"), this.keyCode = ca(e), this.code = e.code, this.ctrlKey = this.ctrlKey || this.keyCode === 5, this.altKey = this.altKey || this.keyCode === 6, this.shiftKey = this.shiftKey || this.keyCode === 4, this.metaKey = this.metaKey || this.keyCode === 57, this._asKeybinding = this._computeKeybinding(), this._asKeyCodeChord = this._computeKeyCodeChord();
  }
  preventDefault() {
    this.browserEvent && this.browserEvent.preventDefault && this.browserEvent.preventDefault();
  }
  stopPropagation() {
    this.browserEvent && this.browserEvent.stopPropagation && this.browserEvent.stopPropagation();
  }
  toKeyCodeChord() {
    return this._asKeyCodeChord;
  }
  equals(t) {
    return this._asKeybinding === t;
  }
  _computeKeybinding() {
    let t = 0;
    this.keyCode !== 5 && this.keyCode !== 4 && this.keyCode !== 6 && this.keyCode !== 57 && (t = this.keyCode);
    let e = 0;
    return this.ctrlKey && (e |= ua), this.altKey && (e |= ha), this.shiftKey && (e |= da), this.metaKey && (e |= fa), e |= t, e;
  }
  _computeKeyCodeChord() {
    let t = 0;
    return this.keyCode !== 5 && this.keyCode !== 4 && this.keyCode !== 6 && this.keyCode !== 57 && (t = this.keyCode), new Rr(this.ctrlKey, this.shiftKey, this.altKey, this.metaKey, t);
  }
};
var wo = /* @__PURE__ */ new WeakMap();
function pa(s15) {
  if (!s15.parent || s15.parent === s15) return null;
  try {
    let t = s15.location, e = s15.parent.location;
    if (t.origin !== "null" && e.origin !== "null" && t.origin !== e.origin) return null;
  } catch {
    return null;
  }
  return s15.parent;
}
var Lr = class {
  static getSameOriginWindowChain(t) {
    let e = wo.get(t);
    if (!e) {
      e = [], wo.set(t, e);
      let i = t, r;
      do
        r = pa(i), r ? e.push({ window: new WeakRef(i), iframeElement: i.frameElement || null }) : e.push({ window: new WeakRef(i), iframeElement: null }), i = r;
      while (i);
    }
    return e.slice(0);
  }
  static getPositionOfChildWindowRelativeToAncestorWindow(t, e) {
    if (!e || t === e) return { top: 0, left: 0 };
    let i = 0, r = 0, n = this.getSameOriginWindowChain(t);
    for (let o2 of n) {
      let l = o2.window.deref();
      if (i += l?.scrollY ?? 0, r += l?.scrollX ?? 0, l === e || !o2.iframeElement) break;
      let a = o2.iframeElement.getBoundingClientRect();
      i += a.top, r += a.left;
    }
    return { top: i, left: r };
  }
};
var qe = class {
  constructor(t, e) {
    this.timestamp = Date.now(), this.browserEvent = e, this.leftButton = e.button === 0, this.middleButton = e.button === 1, this.rightButton = e.button === 2, this.buttons = e.buttons, this.target = e.target, this.detail = e.detail || 1, e.type === "dblclick" && (this.detail = 2), this.ctrlKey = e.ctrlKey, this.shiftKey = e.shiftKey, this.altKey = e.altKey, this.metaKey = e.metaKey, typeof e.pageX == "number" ? (this.posx = e.pageX, this.posy = e.pageY) : (this.posx = e.clientX + this.target.ownerDocument.body.scrollLeft + this.target.ownerDocument.documentElement.scrollLeft, this.posy = e.clientY + this.target.ownerDocument.body.scrollTop + this.target.ownerDocument.documentElement.scrollTop);
    let i = Lr.getPositionOfChildWindowRelativeToAncestorWindow(t, e.view);
    this.posx -= i.left, this.posy -= i.top;
  }
  preventDefault() {
    this.browserEvent.preventDefault();
  }
  stopPropagation() {
    this.browserEvent.stopPropagation();
  }
};
var xi = class {
  constructor(t, e = 0, i = 0) {
    this.browserEvent = t || null, this.target = t ? t.target || t.targetNode || t.srcElement : null, this.deltaY = i, this.deltaX = e;
    let r = false;
    if (Ti) {
      let n = navigator.userAgent.match(/Chrome\/(\d+)/);
      r = (n ? parseInt(n[1]) : 123) <= 122;
    }
    if (t) {
      let n = t, o2 = t, l = t.view?.devicePixelRatio || 1;
      if (typeof n.wheelDeltaY < "u") r ? this.deltaY = n.wheelDeltaY / (120 * l) : this.deltaY = n.wheelDeltaY / 120;
      else if (typeof o2.VERTICAL_AXIS < "u" && o2.axis === o2.VERTICAL_AXIS) this.deltaY = -o2.detail / 3;
      else if (t.type === "wheel") {
        let a = t;
        a.deltaMode === a.DOM_DELTA_LINE ? Ei && !Te ? this.deltaY = -t.deltaY / 3 : this.deltaY = -t.deltaY : this.deltaY = -t.deltaY / 40;
      }
      if (typeof n.wheelDeltaX < "u") Sr && wr ? this.deltaX = -(n.wheelDeltaX / 120) : r ? this.deltaX = n.wheelDeltaX / (120 * l) : this.deltaX = n.wheelDeltaX / 120;
      else if (typeof o2.HORIZONTAL_AXIS < "u" && o2.axis === o2.HORIZONTAL_AXIS) this.deltaX = -t.detail / 3;
      else if (t.type === "wheel") {
        let a = t;
        a.deltaMode === a.DOM_DELTA_LINE ? Ei && !Te ? this.deltaX = -t.deltaX / 3 : this.deltaX = -t.deltaX : this.deltaX = -t.deltaX / 40;
      }
      this.deltaY === 0 && this.deltaX === 0 && t.wheelDelta && (r ? this.deltaY = t.wheelDelta / (120 * l) : this.deltaY = t.wheelDelta / 120);
    }
  }
  preventDefault() {
    this.browserEvent?.preventDefault();
  }
  stopPropagation() {
    this.browserEvent?.stopPropagation();
  }
};
var Do = Object.freeze(function(s15, t) {
  let e = setTimeout(s15.bind(t), 0);
  return { dispose() {
    clearTimeout(e);
  } };
});
var ma;
((i) => {
  function s15(r) {
    return r === i.None || r === i.Cancelled || r instanceof ts ? true : !r || typeof r != "object" ? false : typeof r.isCancellationRequested == "boolean" && typeof r.onCancellationRequested == "function";
  }
  i.isCancellationToken = s15, i.None = Object.freeze({ isCancellationRequested: false, onCancellationRequested: $.None }), i.Cancelled = Object.freeze({ isCancellationRequested: true, onCancellationRequested: Do });
})(ma || (ma = {}));
var ts = class {
  constructor() {
    this._isCancelled = false;
    this._emitter = null;
  }
  cancel() {
    this._isCancelled || (this._isCancelled = true, this._emitter && (this._emitter.fire(void 0), this.dispose()));
  }
  get isCancellationRequested() {
    return this._isCancelled;
  }
  get onCancellationRequested() {
    return this._isCancelled ? Do : (this._emitter || (this._emitter = new v()), this._emitter.event);
  }
  dispose() {
    this._emitter && (this._emitter.dispose(), this._emitter = null);
  }
};
var Ye = class {
  constructor(t, e) {
    this._isDisposed = false;
    this._token = -1, typeof t == "function" && typeof e == "number" && this.setIfNotSet(t, e);
  }
  dispose() {
    this.cancel(), this._isDisposed = true;
  }
  cancel() {
    this._token !== -1 && (clearTimeout(this._token), this._token = -1);
  }
  cancelAndSet(t, e) {
    if (this._isDisposed) throw new Rt("Calling 'cancelAndSet' on a disposed TimeoutTimer");
    this.cancel(), this._token = setTimeout(() => {
      this._token = -1, t();
    }, e);
  }
  setIfNotSet(t, e) {
    if (this._isDisposed) throw new Rt("Calling 'setIfNotSet' on a disposed TimeoutTimer");
    this._token === -1 && (this._token = setTimeout(() => {
      this._token = -1, t();
    }, e));
  }
};
var kr = class {
  constructor() {
    this.disposable = void 0;
    this.isDisposed = false;
  }
  cancel() {
    this.disposable?.dispose(), this.disposable = void 0;
  }
  cancelAndSet(t, e, i = globalThis) {
    if (this.isDisposed) throw new Rt("Calling 'cancelAndSet' on a disposed IntervalTimer");
    this.cancel();
    let r = i.setInterval(() => {
      t();
    }, e);
    this.disposable = C(() => {
      i.clearInterval(r), this.disposable = void 0;
    });
  }
  dispose() {
    this.cancel(), this.isDisposed = true;
  }
};
var ba;
var Ar;
(function() {
  typeof globalThis.requestIdleCallback != "function" || typeof globalThis.cancelIdleCallback != "function" ? Ar = (s15, t) => {
    Eo(() => {
      if (e) return;
      let i = Date.now() + 15;
      t(Object.freeze({ didTimeout: true, timeRemaining() {
        return Math.max(0, i - Date.now());
      } }));
    });
    let e = false;
    return { dispose() {
      e || (e = true);
    } };
  } : Ar = (s15, t, e) => {
    let i = s15.requestIdleCallback(t, typeof e == "number" ? { timeout: e } : void 0), r = false;
    return { dispose() {
      r || (r = true, s15.cancelIdleCallback(i));
    } };
  }, ba = (s15) => Ar(globalThis, s15);
})();
var va;
((e) => {
  async function s15(i) {
    let r, n = await Promise.all(i.map((o2) => o2.then((l) => l, (l) => {
      r || (r = l);
    })));
    if (typeof r < "u") throw r;
    return n;
  }
  e.settled = s15;
  function t(i) {
    return new Promise(async (r, n) => {
      try {
        await i(r, n);
      } catch (o2) {
        n(o2);
      }
    });
  }
  e.withAsyncBody = t;
})(va || (va = {}));
var _e = class _e2 {
  static fromArray(t) {
    return new _e2((e) => {
      e.emitMany(t);
    });
  }
  static fromPromise(t) {
    return new _e2(async (e) => {
      e.emitMany(await t);
    });
  }
  static fromPromises(t) {
    return new _e2(async (e) => {
      await Promise.all(t.map(async (i) => e.emitOne(await i)));
    });
  }
  static merge(t) {
    return new _e2(async (e) => {
      await Promise.all(t.map(async (i) => {
        for await (let r of i) e.emitOne(r);
      }));
    });
  }
  constructor(t, e) {
    this._state = 0, this._results = [], this._error = null, this._onReturn = e, this._onStateChanged = new v(), queueMicrotask(async () => {
      let i = { emitOne: (r) => this.emitOne(r), emitMany: (r) => this.emitMany(r), reject: (r) => this.reject(r) };
      try {
        await Promise.resolve(t(i)), this.resolve();
      } catch (r) {
        this.reject(r);
      } finally {
        i.emitOne = void 0, i.emitMany = void 0, i.reject = void 0;
      }
    });
  }
  [Symbol.asyncIterator]() {
    let t = 0;
    return { next: async () => {
      do {
        if (this._state === 2) throw this._error;
        if (t < this._results.length) return { done: false, value: this._results[t++] };
        if (this._state === 1) return { done: true, value: void 0 };
        await $.toPromise(this._onStateChanged.event);
      } while (true);
    }, return: async () => (this._onReturn?.(), { done: true, value: void 0 }) };
  }
  static map(t, e) {
    return new _e2(async (i) => {
      for await (let r of t) i.emitOne(e(r));
    });
  }
  map(t) {
    return _e2.map(this, t);
  }
  static filter(t, e) {
    return new _e2(async (i) => {
      for await (let r of t) e(r) && i.emitOne(r);
    });
  }
  filter(t) {
    return _e2.filter(this, t);
  }
  static coalesce(t) {
    return _e2.filter(t, (e) => !!e);
  }
  coalesce() {
    return _e2.coalesce(this);
  }
  static async toPromise(t) {
    let e = [];
    for await (let i of t) e.push(i);
    return e;
  }
  toPromise() {
    return _e2.toPromise(this);
  }
  emitOne(t) {
    this._state === 0 && (this._results.push(t), this._onStateChanged.fire());
  }
  emitMany(t) {
    this._state === 0 && (this._results = this._results.concat(t), this._onStateChanged.fire());
  }
  resolve() {
    this._state === 0 && (this._state = 1, this._onStateChanged.fire());
  }
  reject(t) {
    this._state === 0 && (this._state = 2, this._error = t, this._onStateChanged.fire());
  }
};
_e.EMPTY = _e.fromArray([]);
function Lo(s15) {
  return 55296 <= s15 && s15 <= 56319;
}
function is(s15) {
  return 56320 <= s15 && s15 <= 57343;
}
function Ao(s15, t) {
  return (s15 - 55296 << 10) + (t - 56320) + 65536;
}
function Mo(s15) {
  return ns(s15, 0);
}
function ns(s15, t) {
  switch (typeof s15) {
    case "object":
      return s15 === null ? je(349, t) : Array.isArray(s15) ? Ea(s15, t) : Ta(s15, t);
    case "string":
      return Po(s15, t);
    case "boolean":
      return Sa(s15, t);
    case "number":
      return je(s15, t);
    case "undefined":
      return je(937, t);
    default:
      return je(617, t);
  }
}
function je(s15, t) {
  return (t << 5) - t + s15 | 0;
}
function Sa(s15, t) {
  return je(s15 ? 433 : 863, t);
}
function Po(s15, t) {
  t = je(149417, t);
  for (let e = 0, i = s15.length; e < i; e++) t = je(s15.charCodeAt(e), t);
  return t;
}
function Ea(s15, t) {
  return t = je(104579, t), s15.reduce((e, i) => ns(i, e), t);
}
function Ta(s15, t) {
  return t = je(181387, t), Object.keys(s15).sort().reduce((e, i) => (e = Po(i, e), ns(s15[i], e)), t);
}
function rs(s15, t, e = 32) {
  let i = e - t, r = ~((1 << i) - 1);
  return (s15 << t | (r & s15) >>> i) >>> 0;
}
function ko(s15, t = 0, e = s15.byteLength, i = 0) {
  for (let r = 0; r < e; r++) s15[t + r] = i;
}
function Ia(s15, t, e = "0") {
  for (; s15.length < t; ) s15 = e + s15;
  return s15;
}
function wi(s15, t = 32) {
  return s15 instanceof ArrayBuffer ? Array.from(new Uint8Array(s15)).map((e) => e.toString(16).padStart(2, "0")).join("") : Ia((s15 >>> 0).toString(16), t / 4);
}
var Cr = class Cr2 {
  constructor() {
    this._h0 = 1732584193;
    this._h1 = 4023233417;
    this._h2 = 2562383102;
    this._h3 = 271733878;
    this._h4 = 3285377520;
    this._buff = new Uint8Array(67), this._buffDV = new DataView(this._buff.buffer), this._buffLen = 0, this._totalLen = 0, this._leftoverHighSurrogate = 0, this._finished = false;
  }
  update(t) {
    let e = t.length;
    if (e === 0) return;
    let i = this._buff, r = this._buffLen, n = this._leftoverHighSurrogate, o2, l;
    for (n !== 0 ? (o2 = n, l = -1, n = 0) : (o2 = t.charCodeAt(0), l = 0); ; ) {
      let a = o2;
      if (Lo(o2)) if (l + 1 < e) {
        let u = t.charCodeAt(l + 1);
        is(u) ? (l++, a = Ao(o2, u)) : a = 65533;
      } else {
        n = o2;
        break;
      }
      else is(o2) && (a = 65533);
      if (r = this._push(i, r, a), l++, l < e) o2 = t.charCodeAt(l);
      else break;
    }
    this._buffLen = r, this._leftoverHighSurrogate = n;
  }
  _push(t, e, i) {
    return i < 128 ? t[e++] = i : i < 2048 ? (t[e++] = 192 | (i & 1984) >>> 6, t[e++] = 128 | (i & 63) >>> 0) : i < 65536 ? (t[e++] = 224 | (i & 61440) >>> 12, t[e++] = 128 | (i & 4032) >>> 6, t[e++] = 128 | (i & 63) >>> 0) : (t[e++] = 240 | (i & 1835008) >>> 18, t[e++] = 128 | (i & 258048) >>> 12, t[e++] = 128 | (i & 4032) >>> 6, t[e++] = 128 | (i & 63) >>> 0), e >= 64 && (this._step(), e -= 64, this._totalLen += 64, t[0] = t[64], t[1] = t[65], t[2] = t[66]), e;
  }
  digest() {
    return this._finished || (this._finished = true, this._leftoverHighSurrogate && (this._leftoverHighSurrogate = 0, this._buffLen = this._push(this._buff, this._buffLen, 65533)), this._totalLen += this._buffLen, this._wrapUp()), wi(this._h0) + wi(this._h1) + wi(this._h2) + wi(this._h3) + wi(this._h4);
  }
  _wrapUp() {
    this._buff[this._buffLen++] = 128, ko(this._buff, this._buffLen), this._buffLen > 56 && (this._step(), ko(this._buff));
    let t = 8 * this._totalLen;
    this._buffDV.setUint32(56, Math.floor(t / 4294967296), false), this._buffDV.setUint32(60, t % 4294967296, false), this._step();
  }
  _step() {
    let t = Cr2._bigBlock32, e = this._buffDV;
    for (let c = 0; c < 64; c += 4) t.setUint32(c, e.getUint32(c, false), false);
    for (let c = 64; c < 320; c += 4) t.setUint32(c, rs(t.getUint32(c - 12, false) ^ t.getUint32(c - 32, false) ^ t.getUint32(c - 56, false) ^ t.getUint32(c - 64, false), 1), false);
    let i = this._h0, r = this._h1, n = this._h2, o2 = this._h3, l = this._h4, a, u, h2;
    for (let c = 0; c < 80; c++) c < 20 ? (a = r & n | ~r & o2, u = 1518500249) : c < 40 ? (a = r ^ n ^ o2, u = 1859775393) : c < 60 ? (a = r & n | r & o2 | n & o2, u = 2400959708) : (a = r ^ n ^ o2, u = 3395469782), h2 = rs(i, 5) + a + l + u + t.getUint32(c * 4, false) & 4294967295, l = o2, o2 = n, n = rs(r, 30), r = i, i = h2;
    this._h0 = this._h0 + i & 4294967295, this._h1 = this._h1 + r & 4294967295, this._h2 = this._h2 + n & 4294967295, this._h3 = this._h3 + o2 & 4294967295, this._h4 = this._h4 + l & 4294967295;
  }
};
Cr._bigBlock32 = new DataView(new ArrayBuffer(320));
var { registerWindow: Bh, getWindow: be, getDocument: Nh, getWindows: Fh, getWindowsCount: Hh, getWindowId: Oo, getWindowById: Wh, hasWindow: Uh, onDidRegisterWindow: No, onWillUnregisterWindow: Kh, onDidUnregisterWindow: zh } = (function() {
  let s15 = /* @__PURE__ */ new Map();
  fe;
  let t = { window: fe, disposables: new Ee() };
  s15.set(fe.vscodeWindowId, t);
  let e = new v(), i = new v(), r = new v();
  function n(o2, l) {
    return (typeof o2 == "number" ? s15.get(o2) : void 0) ?? (l ? t : void 0);
  }
  return { onDidRegisterWindow: e.event, onWillUnregisterWindow: r.event, onDidUnregisterWindow: i.event, registerWindow(o2) {
    if (s15.has(o2.vscodeWindowId)) return D.None;
    let l = new Ee(), a = { window: o2, disposables: l.add(new Ee()) };
    return s15.set(o2.vscodeWindowId, a), l.add(C(() => {
      s15.delete(o2.vscodeWindowId), i.fire(o2);
    })), l.add(L(o2, Y.BEFORE_UNLOAD, () => {
      r.fire(o2);
    })), e.fire(a), l;
  }, getWindows() {
    return s15.values();
  }, getWindowsCount() {
    return s15.size;
  }, getWindowId(o2) {
    return o2.vscodeWindowId;
  }, hasWindow(o2) {
    return s15.has(o2);
  }, getWindowById: n, getWindow(o2) {
    let l = o2;
    if (l?.ownerDocument?.defaultView) return l.ownerDocument.defaultView.window;
    let a = o2;
    return a?.view ? a.view.window : fe;
  }, getDocument(o2) {
    return be(o2).document;
  } };
})();
var ss = class {
  constructor(t, e, i, r) {
    this._node = t, this._type = e, this._handler = i, this._options = r || false, this._node.addEventListener(this._type, this._handler, this._options);
  }
  dispose() {
    this._handler && (this._node.removeEventListener(this._type, this._handler, this._options), this._node = null, this._handler = null);
  }
};
function L(s15, t, e, i) {
  return new ss(s15, t, e, i);
}
function ya(s15, t) {
  return function(e) {
    return t(new qe(s15, e));
  };
}
function xa(s15) {
  return function(t) {
    return s15(new ft(t));
  };
}
var os = function(t, e, i, r) {
  let n = i;
  return e === "click" || e === "mousedown" || e === "contextmenu" ? n = ya(be(t), i) : (e === "keydown" || e === "keypress" || e === "keyup") && (n = xa(i)), L(t, e, n, r);
};
var wa;
var mt;
var Mr = class extends kr {
  constructor(t) {
    super(), this.defaultTarget = t && be(t);
  }
  cancelAndSet(t, e, i) {
    return super.cancelAndSet(t, e, i ?? this.defaultTarget);
  }
};
var Di = class {
  constructor(t, e = 0) {
    this._runner = t, this.priority = e, this._canceled = false;
  }
  dispose() {
    this._canceled = true;
  }
  execute() {
    if (!this._canceled) try {
      this._runner();
    } catch (t) {
      Lt(t);
    }
  }
  static sort(t, e) {
    return e.priority - t.priority;
  }
};
(function() {
  let s15 = /* @__PURE__ */ new Map(), t = /* @__PURE__ */ new Map(), e = /* @__PURE__ */ new Map(), i = /* @__PURE__ */ new Map(), r = (n) => {
    e.set(n, false);
    let o2 = s15.get(n) ?? [];
    for (t.set(n, o2), s15.set(n, []), i.set(n, true); o2.length > 0; ) o2.sort(Di.sort), o2.shift().execute();
    i.set(n, false);
  };
  mt = (n, o2, l = 0) => {
    let a = Oo(n), u = new Di(o2, l), h2 = s15.get(a);
    return h2 || (h2 = [], s15.set(a, h2)), h2.push(u), e.get(a) || (e.set(a, true), n.requestAnimationFrame(() => r(a))), u;
  }, wa = (n, o2, l) => {
    let a = Oo(n);
    if (i.get(a)) {
      let u = new Di(o2, l), h2 = t.get(a);
      return h2 || (h2 = [], t.set(a, h2)), h2.push(u), u;
    } else return mt(n, o2, l);
  };
})();
var pt = class pt2 {
  constructor(t, e) {
    this.width = t;
    this.height = e;
  }
  with(t = this.width, e = this.height) {
    return t !== this.width || e !== this.height ? new pt2(t, e) : this;
  }
  static is(t) {
    return typeof t == "object" && typeof t.height == "number" && typeof t.width == "number";
  }
  static lift(t) {
    return t instanceof pt2 ? t : new pt2(t.width, t.height);
  }
  static equals(t, e) {
    return t === e ? true : !t || !e ? false : t.width === e.width && t.height === e.height;
  }
};
pt.None = new pt(0, 0);
function Fo(s15) {
  let t = s15.getBoundingClientRect(), e = be(s15);
  return { left: t.left + e.scrollX, top: t.top + e.scrollY, width: t.width, height: t.height };
}
var Gh = new class {
  constructor() {
    this.mutationObservers = /* @__PURE__ */ new Map();
  }
  observe(s15, t, e) {
    let i = this.mutationObservers.get(s15);
    i || (i = /* @__PURE__ */ new Map(), this.mutationObservers.set(s15, i));
    let r = Mo(e), n = i.get(r);
    if (n) n.users += 1;
    else {
      let o2 = new v(), l = new MutationObserver((u) => o2.fire(u));
      l.observe(s15, e);
      let a = n = { users: 1, observer: l, onDidMutate: o2.event };
      t.add(C(() => {
        a.users -= 1, a.users === 0 && (o2.dispose(), l.disconnect(), i?.delete(r), i?.size === 0 && this.mutationObservers.delete(s15));
      })), i.set(r, n);
    }
    return n.onDidMutate;
  }
}();
var Y = { CLICK: "click", AUXCLICK: "auxclick", DBLCLICK: "dblclick", MOUSE_UP: "mouseup", MOUSE_DOWN: "mousedown", MOUSE_OVER: "mouseover", MOUSE_MOVE: "mousemove", MOUSE_OUT: "mouseout", MOUSE_ENTER: "mouseenter", MOUSE_LEAVE: "mouseleave", MOUSE_WHEEL: "wheel", POINTER_UP: "pointerup", POINTER_DOWN: "pointerdown", POINTER_MOVE: "pointermove", POINTER_LEAVE: "pointerleave", CONTEXT_MENU: "contextmenu", WHEEL: "wheel", KEY_DOWN: "keydown", KEY_PRESS: "keypress", KEY_UP: "keyup", LOAD: "load", BEFORE_UNLOAD: "beforeunload", UNLOAD: "unload", PAGE_SHOW: "pageshow", PAGE_HIDE: "pagehide", PASTE: "paste", ABORT: "abort", ERROR: "error", RESIZE: "resize", SCROLL: "scroll", FULLSCREEN_CHANGE: "fullscreenchange", WK_FULLSCREEN_CHANGE: "webkitfullscreenchange", SELECT: "select", CHANGE: "change", SUBMIT: "submit", RESET: "reset", FOCUS: "focus", FOCUS_IN: "focusin", FOCUS_OUT: "focusout", BLUR: "blur", INPUT: "input", STORAGE: "storage", DRAG_START: "dragstart", DRAG: "drag", DRAG_ENTER: "dragenter", DRAG_LEAVE: "dragleave", DRAG_OVER: "dragover", DROP: "drop", DRAG_END: "dragend", ANIMATION_START: Bt ? "webkitAnimationStart" : "animationstart", ANIMATION_END: Bt ? "webkitAnimationEnd" : "animationend", ANIMATION_ITERATION: Bt ? "webkitAnimationIteration" : "animationiteration" };
var Da = /([\w\-]+)?(#([\w\-]+))?((\.([\w\-]+))*)/;
function Ho(s15, t, e, ...i) {
  let r = Da.exec(t);
  if (!r) throw new Error("Bad use of emmet");
  let n = r[1] || "div", o2;
  return s15 !== "http://www.w3.org/1999/xhtml" ? o2 = document.createElementNS(s15, n) : o2 = document.createElement(n), r[3] && (o2.id = r[3]), r[4] && (o2.className = r[4].replace(/\./g, " ").trim()), e && Object.entries(e).forEach(([l, a]) => {
    typeof a > "u" || (/^on\w+$/.test(l) ? o2[l] = a : l === "selected" ? a && o2.setAttribute(l, "true") : o2.setAttribute(l, a));
  }), o2.append(...i), o2;
}
function Ra(s15, t, ...e) {
  return Ho("http://www.w3.org/1999/xhtml", s15, t, ...e);
}
Ra.SVG = function(s15, t, ...e) {
  return Ho("http://www.w3.org/2000/svg", s15, t, ...e);
};
var ls = class {
  constructor(t) {
    this.domNode = t;
    this._maxWidth = "";
    this._width = "";
    this._height = "";
    this._top = "";
    this._left = "";
    this._bottom = "";
    this._right = "";
    this._paddingTop = "";
    this._paddingLeft = "";
    this._paddingBottom = "";
    this._paddingRight = "";
    this._fontFamily = "";
    this._fontWeight = "";
    this._fontSize = "";
    this._fontStyle = "";
    this._fontFeatureSettings = "";
    this._fontVariationSettings = "";
    this._textDecoration = "";
    this._lineHeight = "";
    this._letterSpacing = "";
    this._className = "";
    this._display = "";
    this._position = "";
    this._visibility = "";
    this._color = "";
    this._backgroundColor = "";
    this._layerHint = false;
    this._contain = "none";
    this._boxShadow = "";
  }
  setMaxWidth(t) {
    let e = Ie(t);
    this._maxWidth !== e && (this._maxWidth = e, this.domNode.style.maxWidth = this._maxWidth);
  }
  setWidth(t) {
    let e = Ie(t);
    this._width !== e && (this._width = e, this.domNode.style.width = this._width);
  }
  setHeight(t) {
    let e = Ie(t);
    this._height !== e && (this._height = e, this.domNode.style.height = this._height);
  }
  setTop(t) {
    let e = Ie(t);
    this._top !== e && (this._top = e, this.domNode.style.top = this._top);
  }
  setLeft(t) {
    let e = Ie(t);
    this._left !== e && (this._left = e, this.domNode.style.left = this._left);
  }
  setBottom(t) {
    let e = Ie(t);
    this._bottom !== e && (this._bottom = e, this.domNode.style.bottom = this._bottom);
  }
  setRight(t) {
    let e = Ie(t);
    this._right !== e && (this._right = e, this.domNode.style.right = this._right);
  }
  setPaddingTop(t) {
    let e = Ie(t);
    this._paddingTop !== e && (this._paddingTop = e, this.domNode.style.paddingTop = this._paddingTop);
  }
  setPaddingLeft(t) {
    let e = Ie(t);
    this._paddingLeft !== e && (this._paddingLeft = e, this.domNode.style.paddingLeft = this._paddingLeft);
  }
  setPaddingBottom(t) {
    let e = Ie(t);
    this._paddingBottom !== e && (this._paddingBottom = e, this.domNode.style.paddingBottom = this._paddingBottom);
  }
  setPaddingRight(t) {
    let e = Ie(t);
    this._paddingRight !== e && (this._paddingRight = e, this.domNode.style.paddingRight = this._paddingRight);
  }
  setFontFamily(t) {
    this._fontFamily !== t && (this._fontFamily = t, this.domNode.style.fontFamily = this._fontFamily);
  }
  setFontWeight(t) {
    this._fontWeight !== t && (this._fontWeight = t, this.domNode.style.fontWeight = this._fontWeight);
  }
  setFontSize(t) {
    let e = Ie(t);
    this._fontSize !== e && (this._fontSize = e, this.domNode.style.fontSize = this._fontSize);
  }
  setFontStyle(t) {
    this._fontStyle !== t && (this._fontStyle = t, this.domNode.style.fontStyle = this._fontStyle);
  }
  setFontFeatureSettings(t) {
    this._fontFeatureSettings !== t && (this._fontFeatureSettings = t, this.domNode.style.fontFeatureSettings = this._fontFeatureSettings);
  }
  setFontVariationSettings(t) {
    this._fontVariationSettings !== t && (this._fontVariationSettings = t, this.domNode.style.fontVariationSettings = this._fontVariationSettings);
  }
  setTextDecoration(t) {
    this._textDecoration !== t && (this._textDecoration = t, this.domNode.style.textDecoration = this._textDecoration);
  }
  setLineHeight(t) {
    let e = Ie(t);
    this._lineHeight !== e && (this._lineHeight = e, this.domNode.style.lineHeight = this._lineHeight);
  }
  setLetterSpacing(t) {
    let e = Ie(t);
    this._letterSpacing !== e && (this._letterSpacing = e, this.domNode.style.letterSpacing = this._letterSpacing);
  }
  setClassName(t) {
    this._className !== t && (this._className = t, this.domNode.className = this._className);
  }
  toggleClassName(t, e) {
    this.domNode.classList.toggle(t, e), this._className = this.domNode.className;
  }
  setDisplay(t) {
    this._display !== t && (this._display = t, this.domNode.style.display = this._display);
  }
  setPosition(t) {
    this._position !== t && (this._position = t, this.domNode.style.position = this._position);
  }
  setVisibility(t) {
    this._visibility !== t && (this._visibility = t, this.domNode.style.visibility = this._visibility);
  }
  setColor(t) {
    this._color !== t && (this._color = t, this.domNode.style.color = this._color);
  }
  setBackgroundColor(t) {
    this._backgroundColor !== t && (this._backgroundColor = t, this.domNode.style.backgroundColor = this._backgroundColor);
  }
  setLayerHinting(t) {
    this._layerHint !== t && (this._layerHint = t, this.domNode.style.transform = this._layerHint ? "translate3d(0px, 0px, 0px)" : "");
  }
  setBoxShadow(t) {
    this._boxShadow !== t && (this._boxShadow = t, this.domNode.style.boxShadow = t);
  }
  setContain(t) {
    this._contain !== t && (this._contain = t, this.domNode.style.contain = this._contain);
  }
  setAttribute(t, e) {
    this.domNode.setAttribute(t, e);
  }
  removeAttribute(t) {
    this.domNode.removeAttribute(t);
  }
  appendChild(t) {
    this.domNode.appendChild(t.domNode);
  }
  removeChild(t) {
    this.domNode.removeChild(t.domNode);
  }
};
function Ie(s15) {
  return typeof s15 == "number" ? `${s15}px` : s15;
}
function _t(s15) {
  return new ls(s15);
}
var Wt = class {
  constructor() {
    this._hooks = new Ee();
    this._pointerMoveCallback = null;
    this._onStopCallback = null;
  }
  dispose() {
    this.stopMonitoring(false), this._hooks.dispose();
  }
  stopMonitoring(t, e) {
    if (!this.isMonitoring()) return;
    this._hooks.clear(), this._pointerMoveCallback = null;
    let i = this._onStopCallback;
    this._onStopCallback = null, t && i && i(e);
  }
  isMonitoring() {
    return !!this._pointerMoveCallback;
  }
  startMonitoring(t, e, i, r, n) {
    this.isMonitoring() && this.stopMonitoring(false), this._pointerMoveCallback = r, this._onStopCallback = n;
    let o2 = t;
    try {
      t.setPointerCapture(e), this._hooks.add(C(() => {
        try {
          t.releasePointerCapture(e);
        } catch {
        }
      }));
    } catch {
      o2 = be(t);
    }
    this._hooks.add(L(o2, Y.POINTER_MOVE, (l) => {
      if (l.buttons !== i) {
        this.stopMonitoring(true);
        return;
      }
      l.preventDefault(), this._pointerMoveCallback(l);
    })), this._hooks.add(L(o2, Y.POINTER_UP, (l) => this.stopMonitoring(true)));
  }
};
function Wo(s15, t, e) {
  let i = null, r = null;
  if (typeof e.value == "function" ? (i = "value", r = e.value, r.length !== 0 && console.warn("Memoize should only be used in functions with zero parameters")) : typeof e.get == "function" && (i = "get", r = e.get), !r) throw new Error("not supported");
  let n = `$memoize$${t}`;
  e[i] = function(...o2) {
    return this.hasOwnProperty(n) || Object.defineProperty(this, n, { configurable: false, enumerable: false, writable: false, value: r.apply(this, o2) }), this[n];
  };
}
var He;
((n) => (n.Tap = "-xterm-gesturetap", n.Change = "-xterm-gesturechange", n.Start = "-xterm-gesturestart", n.End = "-xterm-gesturesend", n.Contextmenu = "-xterm-gesturecontextmenu"))(He || (He = {}));
var Q = class Q2 extends D {
  constructor() {
    super();
    this.dispatched = false;
    this.targets = new Ct();
    this.ignoreTargets = new Ct();
    this.activeTouches = {}, this.handle = null, this._lastSetTapCountTime = 0, this._register($.runAndSubscribe(No, ({ window: e, disposables: i }) => {
      i.add(L(e.document, "touchstart", (r) => this.onTouchStart(r), { passive: false })), i.add(L(e.document, "touchend", (r) => this.onTouchEnd(e, r))), i.add(L(e.document, "touchmove", (r) => this.onTouchMove(r), { passive: false }));
    }, { window: fe, disposables: this._store }));
  }
  static addTarget(e) {
    if (!Q2.isTouchDevice()) return D.None;
    Q2.INSTANCE || (Q2.INSTANCE = Gn(new Q2()));
    let i = Q2.INSTANCE.targets.push(e);
    return C(i);
  }
  static ignoreTarget(e) {
    if (!Q2.isTouchDevice()) return D.None;
    Q2.INSTANCE || (Q2.INSTANCE = Gn(new Q2()));
    let i = Q2.INSTANCE.ignoreTargets.push(e);
    return C(i);
  }
  static isTouchDevice() {
    return "ontouchstart" in fe || navigator.maxTouchPoints > 0;
  }
  dispose() {
    this.handle && (this.handle.dispose(), this.handle = null), super.dispose();
  }
  onTouchStart(e) {
    let i = Date.now();
    this.handle && (this.handle.dispose(), this.handle = null);
    for (let r = 0, n = e.targetTouches.length; r < n; r++) {
      let o2 = e.targetTouches.item(r);
      this.activeTouches[o2.identifier] = { id: o2.identifier, initialTarget: o2.target, initialTimeStamp: i, initialPageX: o2.pageX, initialPageY: o2.pageY, rollingTimestamps: [i], rollingPageX: [o2.pageX], rollingPageY: [o2.pageY] };
      let l = this.newGestureEvent(He.Start, o2.target);
      l.pageX = o2.pageX, l.pageY = o2.pageY, this.dispatchEvent(l);
    }
    this.dispatched && (e.preventDefault(), e.stopPropagation(), this.dispatched = false);
  }
  onTouchEnd(e, i) {
    let r = Date.now(), n = Object.keys(this.activeTouches).length;
    for (let o2 = 0, l = i.changedTouches.length; o2 < l; o2++) {
      let a = i.changedTouches.item(o2);
      if (!this.activeTouches.hasOwnProperty(String(a.identifier))) {
        console.warn("move of an UNKNOWN touch", a);
        continue;
      }
      let u = this.activeTouches[a.identifier], h2 = Date.now() - u.initialTimeStamp;
      if (h2 < Q2.HOLD_DELAY && Math.abs(u.initialPageX - Se(u.rollingPageX)) < 30 && Math.abs(u.initialPageY - Se(u.rollingPageY)) < 30) {
        let c = this.newGestureEvent(He.Tap, u.initialTarget);
        c.pageX = Se(u.rollingPageX), c.pageY = Se(u.rollingPageY), this.dispatchEvent(c);
      } else if (h2 >= Q2.HOLD_DELAY && Math.abs(u.initialPageX - Se(u.rollingPageX)) < 30 && Math.abs(u.initialPageY - Se(u.rollingPageY)) < 30) {
        let c = this.newGestureEvent(He.Contextmenu, u.initialTarget);
        c.pageX = Se(u.rollingPageX), c.pageY = Se(u.rollingPageY), this.dispatchEvent(c);
      } else if (n === 1) {
        let c = Se(u.rollingPageX), d = Se(u.rollingPageY), _2 = Se(u.rollingTimestamps) - u.rollingTimestamps[0], p = c - u.rollingPageX[0], m = d - u.rollingPageY[0], f = [...this.targets].filter((A) => u.initialTarget instanceof Node && A.contains(u.initialTarget));
        this.inertia(e, f, r, Math.abs(p) / _2, p > 0 ? 1 : -1, c, Math.abs(m) / _2, m > 0 ? 1 : -1, d);
      }
      this.dispatchEvent(this.newGestureEvent(He.End, u.initialTarget)), delete this.activeTouches[a.identifier];
    }
    this.dispatched && (i.preventDefault(), i.stopPropagation(), this.dispatched = false);
  }
  newGestureEvent(e, i) {
    let r = document.createEvent("CustomEvent");
    return r.initEvent(e, false, true), r.initialTarget = i, r.tapCount = 0, r;
  }
  dispatchEvent(e) {
    if (e.type === He.Tap) {
      let i = (/* @__PURE__ */ new Date()).getTime(), r = 0;
      i - this._lastSetTapCountTime > Q2.CLEAR_TAP_COUNT_TIME ? r = 1 : r = 2, this._lastSetTapCountTime = i, e.tapCount = r;
    } else (e.type === He.Change || e.type === He.Contextmenu) && (this._lastSetTapCountTime = 0);
    if (e.initialTarget instanceof Node) {
      for (let r of this.ignoreTargets) if (r.contains(e.initialTarget)) return;
      let i = [];
      for (let r of this.targets) if (r.contains(e.initialTarget)) {
        let n = 0, o2 = e.initialTarget;
        for (; o2 && o2 !== r; ) n++, o2 = o2.parentElement;
        i.push([n, r]);
      }
      i.sort((r, n) => r[0] - n[0]);
      for (let [r, n] of i) n.dispatchEvent(e), this.dispatched = true;
    }
  }
  inertia(e, i, r, n, o2, l, a, u, h2) {
    this.handle = mt(e, () => {
      let c = Date.now(), d = c - r, _2 = 0, p = 0, m = true;
      n += Q2.SCROLL_FRICTION * d, a += Q2.SCROLL_FRICTION * d, n > 0 && (m = false, _2 = o2 * n * d), a > 0 && (m = false, p = u * a * d);
      let f = this.newGestureEvent(He.Change);
      f.translationX = _2, f.translationY = p, i.forEach((A) => A.dispatchEvent(f)), m || this.inertia(e, i, c, n, o2, l + _2, a, u, h2 + p);
    });
  }
  onTouchMove(e) {
    let i = Date.now();
    for (let r = 0, n = e.changedTouches.length; r < n; r++) {
      let o2 = e.changedTouches.item(r);
      if (!this.activeTouches.hasOwnProperty(String(o2.identifier))) {
        console.warn("end of an UNKNOWN touch", o2);
        continue;
      }
      let l = this.activeTouches[o2.identifier], a = this.newGestureEvent(He.Change, l.initialTarget);
      a.translationX = o2.pageX - Se(l.rollingPageX), a.translationY = o2.pageY - Se(l.rollingPageY), a.pageX = o2.pageX, a.pageY = o2.pageY, this.dispatchEvent(a), l.rollingPageX.length > 3 && (l.rollingPageX.shift(), l.rollingPageY.shift(), l.rollingTimestamps.shift()), l.rollingPageX.push(o2.pageX), l.rollingPageY.push(o2.pageY), l.rollingTimestamps.push(i);
    }
    this.dispatched && (e.preventDefault(), e.stopPropagation(), this.dispatched = false);
  }
};
Q.SCROLL_FRICTION = -5e-3, Q.HOLD_DELAY = 700, Q.CLEAR_TAP_COUNT_TIME = 400, M([Wo], Q, "isTouchDevice", 1);
var Pr = Q;
var lt = class extends D {
  onclick(t, e) {
    this._register(L(t, Y.CLICK, (i) => e(new qe(be(t), i))));
  }
  onmousedown(t, e) {
    this._register(L(t, Y.MOUSE_DOWN, (i) => e(new qe(be(t), i))));
  }
  onmouseover(t, e) {
    this._register(L(t, Y.MOUSE_OVER, (i) => e(new qe(be(t), i))));
  }
  onmouseleave(t, e) {
    this._register(L(t, Y.MOUSE_LEAVE, (i) => e(new qe(be(t), i))));
  }
  onkeydown(t, e) {
    this._register(L(t, Y.KEY_DOWN, (i) => e(new ft(i))));
  }
  onkeyup(t, e) {
    this._register(L(t, Y.KEY_UP, (i) => e(new ft(i))));
  }
  oninput(t, e) {
    this._register(L(t, Y.INPUT, e));
  }
  onblur(t, e) {
    this._register(L(t, Y.BLUR, e));
  }
  onfocus(t, e) {
    this._register(L(t, Y.FOCUS, e));
  }
  onchange(t, e) {
    this._register(L(t, Y.CHANGE, e));
  }
  ignoreGesture(t) {
    return Pr.ignoreTarget(t);
  }
};
var Uo = 11;
var Or = class extends lt {
  constructor(t) {
    super(), this._onActivate = t.onActivate, this.bgDomNode = document.createElement("div"), this.bgDomNode.className = "arrow-background", this.bgDomNode.style.position = "absolute", this.bgDomNode.style.width = t.bgWidth + "px", this.bgDomNode.style.height = t.bgHeight + "px", typeof t.top < "u" && (this.bgDomNode.style.top = "0px"), typeof t.left < "u" && (this.bgDomNode.style.left = "0px"), typeof t.bottom < "u" && (this.bgDomNode.style.bottom = "0px"), typeof t.right < "u" && (this.bgDomNode.style.right = "0px"), this.domNode = document.createElement("div"), this.domNode.className = t.className, this.domNode.style.position = "absolute", this.domNode.style.width = Uo + "px", this.domNode.style.height = Uo + "px", typeof t.top < "u" && (this.domNode.style.top = t.top + "px"), typeof t.left < "u" && (this.domNode.style.left = t.left + "px"), typeof t.bottom < "u" && (this.domNode.style.bottom = t.bottom + "px"), typeof t.right < "u" && (this.domNode.style.right = t.right + "px"), this._pointerMoveMonitor = this._register(new Wt()), this._register(os(this.bgDomNode, Y.POINTER_DOWN, (e) => this._arrowPointerDown(e))), this._register(os(this.domNode, Y.POINTER_DOWN, (e) => this._arrowPointerDown(e))), this._pointerdownRepeatTimer = this._register(new Mr()), this._pointerdownScheduleRepeatTimer = this._register(new Ye());
  }
  _arrowPointerDown(t) {
    if (!t.target || !(t.target instanceof Element)) return;
    let e = () => {
      this._pointerdownRepeatTimer.cancelAndSet(() => this._onActivate(), 1e3 / 24, be(t));
    };
    this._onActivate(), this._pointerdownRepeatTimer.cancel(), this._pointerdownScheduleRepeatTimer.cancelAndSet(e, 200), this._pointerMoveMonitor.startMonitoring(t.target, t.pointerId, t.buttons, (i) => {
    }, () => {
      this._pointerdownRepeatTimer.cancel(), this._pointerdownScheduleRepeatTimer.cancel();
    }), t.preventDefault();
  }
};
var cs = class s9 {
  constructor(t, e, i, r, n, o2, l) {
    this._forceIntegerValues = t;
    this._scrollStateBrand = void 0;
    this._forceIntegerValues && (e = e | 0, i = i | 0, r = r | 0, n = n | 0, o2 = o2 | 0, l = l | 0), this.rawScrollLeft = r, this.rawScrollTop = l, e < 0 && (e = 0), r + e > i && (r = i - e), r < 0 && (r = 0), n < 0 && (n = 0), l + n > o2 && (l = o2 - n), l < 0 && (l = 0), this.width = e, this.scrollWidth = i, this.scrollLeft = r, this.height = n, this.scrollHeight = o2, this.scrollTop = l;
  }
  equals(t) {
    return this.rawScrollLeft === t.rawScrollLeft && this.rawScrollTop === t.rawScrollTop && this.width === t.width && this.scrollWidth === t.scrollWidth && this.scrollLeft === t.scrollLeft && this.height === t.height && this.scrollHeight === t.scrollHeight && this.scrollTop === t.scrollTop;
  }
  withScrollDimensions(t, e) {
    return new s9(this._forceIntegerValues, typeof t.width < "u" ? t.width : this.width, typeof t.scrollWidth < "u" ? t.scrollWidth : this.scrollWidth, e ? this.rawScrollLeft : this.scrollLeft, typeof t.height < "u" ? t.height : this.height, typeof t.scrollHeight < "u" ? t.scrollHeight : this.scrollHeight, e ? this.rawScrollTop : this.scrollTop);
  }
  withScrollPosition(t) {
    return new s9(this._forceIntegerValues, this.width, this.scrollWidth, typeof t.scrollLeft < "u" ? t.scrollLeft : this.rawScrollLeft, this.height, this.scrollHeight, typeof t.scrollTop < "u" ? t.scrollTop : this.rawScrollTop);
  }
  createScrollEvent(t, e) {
    let i = this.width !== t.width, r = this.scrollWidth !== t.scrollWidth, n = this.scrollLeft !== t.scrollLeft, o2 = this.height !== t.height, l = this.scrollHeight !== t.scrollHeight, a = this.scrollTop !== t.scrollTop;
    return { inSmoothScrolling: e, oldWidth: t.width, oldScrollWidth: t.scrollWidth, oldScrollLeft: t.scrollLeft, width: this.width, scrollWidth: this.scrollWidth, scrollLeft: this.scrollLeft, oldHeight: t.height, oldScrollHeight: t.scrollHeight, oldScrollTop: t.scrollTop, height: this.height, scrollHeight: this.scrollHeight, scrollTop: this.scrollTop, widthChanged: i, scrollWidthChanged: r, scrollLeftChanged: n, heightChanged: o2, scrollHeightChanged: l, scrollTopChanged: a };
  }
};
var Ri = class extends D {
  constructor(e) {
    super();
    this._scrollableBrand = void 0;
    this._onScroll = this._register(new v());
    this.onScroll = this._onScroll.event;
    this._smoothScrollDuration = e.smoothScrollDuration, this._scheduleAtNextAnimationFrame = e.scheduleAtNextAnimationFrame, this._state = new cs(e.forceIntegerValues, 0, 0, 0, 0, 0, 0), this._smoothScrolling = null;
  }
  dispose() {
    this._smoothScrolling && (this._smoothScrolling.dispose(), this._smoothScrolling = null), super.dispose();
  }
  setSmoothScrollDuration(e) {
    this._smoothScrollDuration = e;
  }
  validateScrollPosition(e) {
    return this._state.withScrollPosition(e);
  }
  getScrollDimensions() {
    return this._state;
  }
  setScrollDimensions(e, i) {
    let r = this._state.withScrollDimensions(e, i);
    this._setState(r, !!this._smoothScrolling), this._smoothScrolling?.acceptScrollDimensions(this._state);
  }
  getFutureScrollPosition() {
    return this._smoothScrolling ? this._smoothScrolling.to : this._state;
  }
  getCurrentScrollPosition() {
    return this._state;
  }
  setScrollPositionNow(e) {
    let i = this._state.withScrollPosition(e);
    this._smoothScrolling && (this._smoothScrolling.dispose(), this._smoothScrolling = null), this._setState(i, false);
  }
  setScrollPositionSmooth(e, i) {
    if (this._smoothScrollDuration === 0) return this.setScrollPositionNow(e);
    if (this._smoothScrolling) {
      e = { scrollLeft: typeof e.scrollLeft > "u" ? this._smoothScrolling.to.scrollLeft : e.scrollLeft, scrollTop: typeof e.scrollTop > "u" ? this._smoothScrolling.to.scrollTop : e.scrollTop };
      let r = this._state.withScrollPosition(e);
      if (this._smoothScrolling.to.scrollLeft === r.scrollLeft && this._smoothScrolling.to.scrollTop === r.scrollTop) return;
      let n;
      i ? n = new Nr(this._smoothScrolling.from, r, this._smoothScrolling.startTime, this._smoothScrolling.duration) : n = this._smoothScrolling.combine(this._state, r, this._smoothScrollDuration), this._smoothScrolling.dispose(), this._smoothScrolling = n;
    } else {
      let r = this._state.withScrollPosition(e);
      this._smoothScrolling = Nr.start(this._state, r, this._smoothScrollDuration);
    }
    this._smoothScrolling.animationFrameDisposable = this._scheduleAtNextAnimationFrame(() => {
      this._smoothScrolling && (this._smoothScrolling.animationFrameDisposable = null, this._performSmoothScrolling());
    });
  }
  hasPendingScrollAnimation() {
    return !!this._smoothScrolling;
  }
  _performSmoothScrolling() {
    if (!this._smoothScrolling) return;
    let e = this._smoothScrolling.tick(), i = this._state.withScrollPosition(e);
    if (this._setState(i, true), !!this._smoothScrolling) {
      if (e.isDone) {
        this._smoothScrolling.dispose(), this._smoothScrolling = null;
        return;
      }
      this._smoothScrolling.animationFrameDisposable = this._scheduleAtNextAnimationFrame(() => {
        this._smoothScrolling && (this._smoothScrolling.animationFrameDisposable = null, this._performSmoothScrolling());
      });
    }
  }
  _setState(e, i) {
    let r = this._state;
    r.equals(e) || (this._state = e, this._onScroll.fire(this._state.createScrollEvent(r, i)));
  }
};
var Br = class {
  constructor(t, e, i) {
    this.scrollLeft = t, this.scrollTop = e, this.isDone = i;
  }
};
function as(s15, t) {
  let e = t - s15;
  return function(i) {
    return s15 + e * ka(i);
  };
}
function La(s15, t, e) {
  return function(i) {
    return i < e ? s15(i / e) : t((i - e) / (1 - e));
  };
}
var Nr = class s10 {
  constructor(t, e, i, r) {
    this.from = t, this.to = e, this.duration = r, this.startTime = i, this.animationFrameDisposable = null, this._initAnimations();
  }
  _initAnimations() {
    this.scrollLeft = this._initAnimation(this.from.scrollLeft, this.to.scrollLeft, this.to.width), this.scrollTop = this._initAnimation(this.from.scrollTop, this.to.scrollTop, this.to.height);
  }
  _initAnimation(t, e, i) {
    if (Math.abs(t - e) > 2.5 * i) {
      let n, o2;
      return t < e ? (n = t + 0.75 * i, o2 = e - 0.75 * i) : (n = t - 0.75 * i, o2 = e + 0.75 * i), La(as(t, n), as(o2, e), 0.33);
    }
    return as(t, e);
  }
  dispose() {
    this.animationFrameDisposable !== null && (this.animationFrameDisposable.dispose(), this.animationFrameDisposable = null);
  }
  acceptScrollDimensions(t) {
    this.to = t.withScrollPosition(this.to), this._initAnimations();
  }
  tick() {
    return this._tick(Date.now());
  }
  _tick(t) {
    let e = (t - this.startTime) / this.duration;
    if (e < 1) {
      let i = this.scrollLeft(e), r = this.scrollTop(e);
      return new Br(i, r, false);
    }
    return new Br(this.to.scrollLeft, this.to.scrollTop, true);
  }
  combine(t, e, i) {
    return s10.start(t, e, i);
  }
  static start(t, e, i) {
    i = i + 10;
    let r = Date.now() - 10;
    return new s10(t, e, r, i);
  }
};
function Aa(s15) {
  return Math.pow(s15, 3);
}
function ka(s15) {
  return 1 - Aa(1 - s15);
}
var Fr = class extends D {
  constructor(t, e, i) {
    super(), this._visibility = t, this._visibleClassName = e, this._invisibleClassName = i, this._domNode = null, this._isVisible = false, this._isNeeded = false, this._rawShouldBeVisible = false, this._shouldBeVisible = false, this._revealTimer = this._register(new Ye());
  }
  setVisibility(t) {
    this._visibility !== t && (this._visibility = t, this._updateShouldBeVisible());
  }
  setShouldBeVisible(t) {
    this._rawShouldBeVisible = t, this._updateShouldBeVisible();
  }
  _applyVisibilitySetting() {
    return this._visibility === 2 ? false : this._visibility === 3 ? true : this._rawShouldBeVisible;
  }
  _updateShouldBeVisible() {
    let t = this._applyVisibilitySetting();
    this._shouldBeVisible !== t && (this._shouldBeVisible = t, this.ensureVisibility());
  }
  setIsNeeded(t) {
    this._isNeeded !== t && (this._isNeeded = t, this.ensureVisibility());
  }
  setDomNode(t) {
    this._domNode = t, this._domNode.setClassName(this._invisibleClassName), this.setShouldBeVisible(false);
  }
  ensureVisibility() {
    if (!this._isNeeded) {
      this._hide(false);
      return;
    }
    this._shouldBeVisible ? this._reveal() : this._hide(true);
  }
  _reveal() {
    this._isVisible || (this._isVisible = true, this._revealTimer.setIfNotSet(() => {
      this._domNode?.setClassName(this._visibleClassName);
    }, 0));
  }
  _hide(t) {
    this._revealTimer.cancel(), this._isVisible && (this._isVisible = false, this._domNode?.setClassName(this._invisibleClassName + (t ? " fade" : "")));
  }
};
var Ca = 140;
var Ut = class extends lt {
  constructor(t) {
    super(), this._lazyRender = t.lazyRender, this._host = t.host, this._scrollable = t.scrollable, this._scrollByPage = t.scrollByPage, this._scrollbarState = t.scrollbarState, this._visibilityController = this._register(new Fr(t.visibility, "visible scrollbar " + t.extraScrollbarClassName, "invisible scrollbar " + t.extraScrollbarClassName)), this._visibilityController.setIsNeeded(this._scrollbarState.isNeeded()), this._pointerMoveMonitor = this._register(new Wt()), this._shouldRender = true, this.domNode = _t(document.createElement("div")), this.domNode.setAttribute("role", "presentation"), this.domNode.setAttribute("aria-hidden", "true"), this._visibilityController.setDomNode(this.domNode), this.domNode.setPosition("absolute"), this._register(L(this.domNode.domNode, Y.POINTER_DOWN, (e) => this._domNodePointerDown(e)));
  }
  _createArrow(t) {
    let e = this._register(new Or(t));
    this.domNode.domNode.appendChild(e.bgDomNode), this.domNode.domNode.appendChild(e.domNode);
  }
  _createSlider(t, e, i, r) {
    this.slider = _t(document.createElement("div")), this.slider.setClassName("slider"), this.slider.setPosition("absolute"), this.slider.setTop(t), this.slider.setLeft(e), typeof i == "number" && this.slider.setWidth(i), typeof r == "number" && this.slider.setHeight(r), this.slider.setLayerHinting(true), this.slider.setContain("strict"), this.domNode.domNode.appendChild(this.slider.domNode), this._register(L(this.slider.domNode, Y.POINTER_DOWN, (n) => {
      n.button === 0 && (n.preventDefault(), this._sliderPointerDown(n));
    })), this.onclick(this.slider.domNode, (n) => {
      n.leftButton && n.stopPropagation();
    });
  }
  _onElementSize(t) {
    return this._scrollbarState.setVisibleSize(t) && (this._visibilityController.setIsNeeded(this._scrollbarState.isNeeded()), this._shouldRender = true, this._lazyRender || this.render()), this._shouldRender;
  }
  _onElementScrollSize(t) {
    return this._scrollbarState.setScrollSize(t) && (this._visibilityController.setIsNeeded(this._scrollbarState.isNeeded()), this._shouldRender = true, this._lazyRender || this.render()), this._shouldRender;
  }
  _onElementScrollPosition(t) {
    return this._scrollbarState.setScrollPosition(t) && (this._visibilityController.setIsNeeded(this._scrollbarState.isNeeded()), this._shouldRender = true, this._lazyRender || this.render()), this._shouldRender;
  }
  beginReveal() {
    this._visibilityController.setShouldBeVisible(true);
  }
  beginHide() {
    this._visibilityController.setShouldBeVisible(false);
  }
  render() {
    this._shouldRender && (this._shouldRender = false, this._renderDomNode(this._scrollbarState.getRectangleLargeSize(), this._scrollbarState.getRectangleSmallSize()), this._updateSlider(this._scrollbarState.getSliderSize(), this._scrollbarState.getArrowSize() + this._scrollbarState.getSliderPosition()));
  }
  _domNodePointerDown(t) {
    t.target === this.domNode.domNode && this._onPointerDown(t);
  }
  delegatePointerDown(t) {
    let e = this.domNode.domNode.getClientRects()[0].top, i = e + this._scrollbarState.getSliderPosition(), r = e + this._scrollbarState.getSliderPosition() + this._scrollbarState.getSliderSize(), n = this._sliderPointerPosition(t);
    i <= n && n <= r ? t.button === 0 && (t.preventDefault(), this._sliderPointerDown(t)) : this._onPointerDown(t);
  }
  _onPointerDown(t) {
    let e, i;
    if (t.target === this.domNode.domNode && typeof t.offsetX == "number" && typeof t.offsetY == "number") e = t.offsetX, i = t.offsetY;
    else {
      let n = Fo(this.domNode.domNode);
      e = t.pageX - n.left, i = t.pageY - n.top;
    }
    let r = this._pointerDownRelativePosition(e, i);
    this._setDesiredScrollPositionNow(this._scrollByPage ? this._scrollbarState.getDesiredScrollPositionFromOffsetPaged(r) : this._scrollbarState.getDesiredScrollPositionFromOffset(r)), t.button === 0 && (t.preventDefault(), this._sliderPointerDown(t));
  }
  _sliderPointerDown(t) {
    if (!t.target || !(t.target instanceof Element)) return;
    let e = this._sliderPointerPosition(t), i = this._sliderOrthogonalPointerPosition(t), r = this._scrollbarState.clone();
    this.slider.toggleClassName("active", true), this._pointerMoveMonitor.startMonitoring(t.target, t.pointerId, t.buttons, (n) => {
      let o2 = this._sliderOrthogonalPointerPosition(n), l = Math.abs(o2 - i);
      if (wr && l > Ca) {
        this._setDesiredScrollPositionNow(r.getScrollPosition());
        return;
      }
      let u = this._sliderPointerPosition(n) - e;
      this._setDesiredScrollPositionNow(r.getDesiredScrollPositionFromDelta(u));
    }, () => {
      this.slider.toggleClassName("active", false), this._host.onDragEnd();
    }), this._host.onDragStart();
  }
  _setDesiredScrollPositionNow(t) {
    let e = {};
    this.writeScrollPosition(e, t), this._scrollable.setScrollPositionNow(e);
  }
  updateScrollbarSize(t) {
    this._updateScrollbarSize(t), this._scrollbarState.setScrollbarSize(t), this._shouldRender = true, this._lazyRender || this.render();
  }
  isNeeded() {
    return this._scrollbarState.isNeeded();
  }
};
var Kt = class s11 {
  constructor(t, e, i, r, n, o2) {
    this._scrollbarSize = Math.round(e), this._oppositeScrollbarSize = Math.round(i), this._arrowSize = Math.round(t), this._visibleSize = r, this._scrollSize = n, this._scrollPosition = o2, this._computedAvailableSize = 0, this._computedIsNeeded = false, this._computedSliderSize = 0, this._computedSliderRatio = 0, this._computedSliderPosition = 0, this._refreshComputedValues();
  }
  clone() {
    return new s11(this._arrowSize, this._scrollbarSize, this._oppositeScrollbarSize, this._visibleSize, this._scrollSize, this._scrollPosition);
  }
  setVisibleSize(t) {
    let e = Math.round(t);
    return this._visibleSize !== e ? (this._visibleSize = e, this._refreshComputedValues(), true) : false;
  }
  setScrollSize(t) {
    let e = Math.round(t);
    return this._scrollSize !== e ? (this._scrollSize = e, this._refreshComputedValues(), true) : false;
  }
  setScrollPosition(t) {
    let e = Math.round(t);
    return this._scrollPosition !== e ? (this._scrollPosition = e, this._refreshComputedValues(), true) : false;
  }
  setScrollbarSize(t) {
    this._scrollbarSize = Math.round(t);
  }
  setOppositeScrollbarSize(t) {
    this._oppositeScrollbarSize = Math.round(t);
  }
  static _computeValues(t, e, i, r, n) {
    let o2 = Math.max(0, i - t), l = Math.max(0, o2 - 2 * e), a = r > 0 && r > i;
    if (!a) return { computedAvailableSize: Math.round(o2), computedIsNeeded: a, computedSliderSize: Math.round(l), computedSliderRatio: 0, computedSliderPosition: 0 };
    let u = Math.round(Math.max(20, Math.floor(i * l / r))), h2 = (l - u) / (r - i), c = n * h2;
    return { computedAvailableSize: Math.round(o2), computedIsNeeded: a, computedSliderSize: Math.round(u), computedSliderRatio: h2, computedSliderPosition: Math.round(c) };
  }
  _refreshComputedValues() {
    let t = s11._computeValues(this._oppositeScrollbarSize, this._arrowSize, this._visibleSize, this._scrollSize, this._scrollPosition);
    this._computedAvailableSize = t.computedAvailableSize, this._computedIsNeeded = t.computedIsNeeded, this._computedSliderSize = t.computedSliderSize, this._computedSliderRatio = t.computedSliderRatio, this._computedSliderPosition = t.computedSliderPosition;
  }
  getArrowSize() {
    return this._arrowSize;
  }
  getScrollPosition() {
    return this._scrollPosition;
  }
  getRectangleLargeSize() {
    return this._computedAvailableSize;
  }
  getRectangleSmallSize() {
    return this._scrollbarSize;
  }
  isNeeded() {
    return this._computedIsNeeded;
  }
  getSliderSize() {
    return this._computedSliderSize;
  }
  getSliderPosition() {
    return this._computedSliderPosition;
  }
  getDesiredScrollPositionFromOffset(t) {
    if (!this._computedIsNeeded) return 0;
    let e = t - this._arrowSize - this._computedSliderSize / 2;
    return Math.round(e / this._computedSliderRatio);
  }
  getDesiredScrollPositionFromOffsetPaged(t) {
    if (!this._computedIsNeeded) return 0;
    let e = t - this._arrowSize, i = this._scrollPosition;
    return e < this._computedSliderPosition ? i -= this._visibleSize : i += this._visibleSize, i;
  }
  getDesiredScrollPositionFromDelta(t) {
    if (!this._computedIsNeeded) return 0;
    let e = this._computedSliderPosition + t;
    return Math.round(e / this._computedSliderRatio);
  }
};
var Wr = class extends Ut {
  constructor(t, e, i) {
    let r = t.getScrollDimensions(), n = t.getCurrentScrollPosition();
    if (super({ lazyRender: e.lazyRender, host: i, scrollbarState: new Kt(e.horizontalHasArrows ? e.arrowSize : 0, e.horizontal === 2 ? 0 : e.horizontalScrollbarSize, e.vertical === 2 ? 0 : e.verticalScrollbarSize, r.width, r.scrollWidth, n.scrollLeft), visibility: e.horizontal, extraScrollbarClassName: "horizontal", scrollable: t, scrollByPage: e.scrollByPage }), e.horizontalHasArrows) throw new Error("horizontalHasArrows is not supported in xterm.js");
    this._createSlider(Math.floor((e.horizontalScrollbarSize - e.horizontalSliderSize) / 2), 0, void 0, e.horizontalSliderSize);
  }
  _updateSlider(t, e) {
    this.slider.setWidth(t), this.slider.setLeft(e);
  }
  _renderDomNode(t, e) {
    this.domNode.setWidth(t), this.domNode.setHeight(e), this.domNode.setLeft(0), this.domNode.setBottom(0);
  }
  onDidScroll(t) {
    return this._shouldRender = this._onElementScrollSize(t.scrollWidth) || this._shouldRender, this._shouldRender = this._onElementScrollPosition(t.scrollLeft) || this._shouldRender, this._shouldRender = this._onElementSize(t.width) || this._shouldRender, this._shouldRender;
  }
  _pointerDownRelativePosition(t, e) {
    return t;
  }
  _sliderPointerPosition(t) {
    return t.pageX;
  }
  _sliderOrthogonalPointerPosition(t) {
    return t.pageY;
  }
  _updateScrollbarSize(t) {
    this.slider.setHeight(t);
  }
  writeScrollPosition(t, e) {
    t.scrollLeft = e;
  }
  updateOptions(t) {
    this.updateScrollbarSize(t.horizontal === 2 ? 0 : t.horizontalScrollbarSize), this._scrollbarState.setOppositeScrollbarSize(t.vertical === 2 ? 0 : t.verticalScrollbarSize), this._visibilityController.setVisibility(t.horizontal), this._scrollByPage = t.scrollByPage;
  }
};
var Ur = class extends Ut {
  constructor(t, e, i) {
    let r = t.getScrollDimensions(), n = t.getCurrentScrollPosition();
    if (super({ lazyRender: e.lazyRender, host: i, scrollbarState: new Kt(e.verticalHasArrows ? e.arrowSize : 0, e.vertical === 2 ? 0 : e.verticalScrollbarSize, 0, r.height, r.scrollHeight, n.scrollTop), visibility: e.vertical, extraScrollbarClassName: "vertical", scrollable: t, scrollByPage: e.scrollByPage }), e.verticalHasArrows) throw new Error("horizontalHasArrows is not supported in xterm.js");
    this._createSlider(0, Math.floor((e.verticalScrollbarSize - e.verticalSliderSize) / 2), e.verticalSliderSize, void 0);
  }
  _updateSlider(t, e) {
    this.slider.setHeight(t), this.slider.setTop(e);
  }
  _renderDomNode(t, e) {
    this.domNode.setWidth(e), this.domNode.setHeight(t), this.domNode.setRight(0), this.domNode.setTop(0);
  }
  onDidScroll(t) {
    return this._shouldRender = this._onElementScrollSize(t.scrollHeight) || this._shouldRender, this._shouldRender = this._onElementScrollPosition(t.scrollTop) || this._shouldRender, this._shouldRender = this._onElementSize(t.height) || this._shouldRender, this._shouldRender;
  }
  _pointerDownRelativePosition(t, e) {
    return e;
  }
  _sliderPointerPosition(t) {
    return t.pageY;
  }
  _sliderOrthogonalPointerPosition(t) {
    return t.pageX;
  }
  _updateScrollbarSize(t) {
    this.slider.setWidth(t);
  }
  writeScrollPosition(t, e) {
    t.scrollTop = e;
  }
  updateOptions(t) {
    this.updateScrollbarSize(t.vertical === 2 ? 0 : t.verticalScrollbarSize), this._scrollbarState.setOppositeScrollbarSize(0), this._visibilityController.setVisibility(t.vertical), this._scrollByPage = t.scrollByPage;
  }
};
var Ma = 500;
var Ko = 50;
var zo = true;
var us = class {
  constructor(t, e, i) {
    this.timestamp = t, this.deltaX = e, this.deltaY = i, this.score = 0;
  }
};
var zr = class zr2 {
  constructor() {
    this._capacity = 5, this._memory = [], this._front = -1, this._rear = -1;
  }
  isPhysicalMouseWheel() {
    if (this._front === -1 && this._rear === -1) return false;
    let t = 1, e = 0, i = 1, r = this._rear;
    do {
      let n = r === this._front ? t : Math.pow(2, -i);
      if (t -= n, e += this._memory[r].score * n, r === this._front) break;
      r = (this._capacity + r - 1) % this._capacity, i++;
    } while (true);
    return e <= 0.5;
  }
  acceptStandardWheelEvent(t) {
    if (Ti) {
      let e = be(t.browserEvent), i = mo(e);
      this.accept(Date.now(), t.deltaX * i, t.deltaY * i);
    } else this.accept(Date.now(), t.deltaX, t.deltaY);
  }
  accept(t, e, i) {
    let r = null, n = new us(t, e, i);
    this._front === -1 && this._rear === -1 ? (this._memory[0] = n, this._front = 0, this._rear = 0) : (r = this._memory[this._rear], this._rear = (this._rear + 1) % this._capacity, this._rear === this._front && (this._front = (this._front + 1) % this._capacity), this._memory[this._rear] = n), n.score = this._computeScore(n, r);
  }
  _computeScore(t, e) {
    if (Math.abs(t.deltaX) > 0 && Math.abs(t.deltaY) > 0) return 1;
    let i = 0.5;
    if ((!this._isAlmostInt(t.deltaX) || !this._isAlmostInt(t.deltaY)) && (i += 0.25), e) {
      let r = Math.abs(t.deltaX), n = Math.abs(t.deltaY), o2 = Math.abs(e.deltaX), l = Math.abs(e.deltaY), a = Math.max(Math.min(r, o2), 1), u = Math.max(Math.min(n, l), 1), h2 = Math.max(r, o2), c = Math.max(n, l);
      h2 % a === 0 && c % u === 0 && (i -= 0.5);
    }
    return Math.min(Math.max(i, 0), 1);
  }
  _isAlmostInt(t) {
    return Math.abs(Math.round(t) - t) < 0.01;
  }
};
zr.INSTANCE = new zr();
var hs = zr;
var ds = class extends lt {
  constructor(e, i, r) {
    super();
    this._onScroll = this._register(new v());
    this.onScroll = this._onScroll.event;
    this._onWillScroll = this._register(new v());
    this.onWillScroll = this._onWillScroll.event;
    this._options = Pa(i), this._scrollable = r, this._register(this._scrollable.onScroll((o2) => {
      this._onWillScroll.fire(o2), this._onDidScroll(o2), this._onScroll.fire(o2);
    }));
    let n = { onMouseWheel: (o2) => this._onMouseWheel(o2), onDragStart: () => this._onDragStart(), onDragEnd: () => this._onDragEnd() };
    this._verticalScrollbar = this._register(new Ur(this._scrollable, this._options, n)), this._horizontalScrollbar = this._register(new Wr(this._scrollable, this._options, n)), this._domNode = document.createElement("div"), this._domNode.className = "xterm-scrollable-element " + this._options.className, this._domNode.setAttribute("role", "presentation"), this._domNode.style.position = "relative", this._domNode.appendChild(e), this._domNode.appendChild(this._horizontalScrollbar.domNode.domNode), this._domNode.appendChild(this._verticalScrollbar.domNode.domNode), this._options.useShadows ? (this._leftShadowDomNode = _t(document.createElement("div")), this._leftShadowDomNode.setClassName("shadow"), this._domNode.appendChild(this._leftShadowDomNode.domNode), this._topShadowDomNode = _t(document.createElement("div")), this._topShadowDomNode.setClassName("shadow"), this._domNode.appendChild(this._topShadowDomNode.domNode), this._topLeftShadowDomNode = _t(document.createElement("div")), this._topLeftShadowDomNode.setClassName("shadow"), this._domNode.appendChild(this._topLeftShadowDomNode.domNode)) : (this._leftShadowDomNode = null, this._topShadowDomNode = null, this._topLeftShadowDomNode = null), this._listenOnDomNode = this._options.listenOnDomNode || this._domNode, this._mouseWheelToDispose = [], this._setListeningToMouseWheel(this._options.handleMouseWheel), this.onmouseover(this._listenOnDomNode, (o2) => this._onMouseOver(o2)), this.onmouseleave(this._listenOnDomNode, (o2) => this._onMouseLeave(o2)), this._hideTimeout = this._register(new Ye()), this._isDragging = false, this._mouseIsOver = false, this._shouldRender = true, this._revealOnScroll = true;
  }
  get options() {
    return this._options;
  }
  dispose() {
    this._mouseWheelToDispose = Ne(this._mouseWheelToDispose), super.dispose();
  }
  getDomNode() {
    return this._domNode;
  }
  getOverviewRulerLayoutInfo() {
    return { parent: this._domNode, insertBefore: this._verticalScrollbar.domNode.domNode };
  }
  delegateVerticalScrollbarPointerDown(e) {
    this._verticalScrollbar.delegatePointerDown(e);
  }
  getScrollDimensions() {
    return this._scrollable.getScrollDimensions();
  }
  setScrollDimensions(e) {
    this._scrollable.setScrollDimensions(e, false);
  }
  updateClassName(e) {
    this._options.className = e, Te && (this._options.className += " mac"), this._domNode.className = "xterm-scrollable-element " + this._options.className;
  }
  updateOptions(e) {
    typeof e.handleMouseWheel < "u" && (this._options.handleMouseWheel = e.handleMouseWheel, this._setListeningToMouseWheel(this._options.handleMouseWheel)), typeof e.mouseWheelScrollSensitivity < "u" && (this._options.mouseWheelScrollSensitivity = e.mouseWheelScrollSensitivity), typeof e.fastScrollSensitivity < "u" && (this._options.fastScrollSensitivity = e.fastScrollSensitivity), typeof e.scrollPredominantAxis < "u" && (this._options.scrollPredominantAxis = e.scrollPredominantAxis), typeof e.horizontal < "u" && (this._options.horizontal = e.horizontal), typeof e.vertical < "u" && (this._options.vertical = e.vertical), typeof e.horizontalScrollbarSize < "u" && (this._options.horizontalScrollbarSize = e.horizontalScrollbarSize), typeof e.verticalScrollbarSize < "u" && (this._options.verticalScrollbarSize = e.verticalScrollbarSize), typeof e.scrollByPage < "u" && (this._options.scrollByPage = e.scrollByPage), this._horizontalScrollbar.updateOptions(this._options), this._verticalScrollbar.updateOptions(this._options), this._options.lazyRender || this._render();
  }
  setRevealOnScroll(e) {
    this._revealOnScroll = e;
  }
  delegateScrollFromMouseWheelEvent(e) {
    this._onMouseWheel(new xi(e));
  }
  _setListeningToMouseWheel(e) {
    if (this._mouseWheelToDispose.length > 0 !== e && (this._mouseWheelToDispose = Ne(this._mouseWheelToDispose), e)) {
      let r = (n) => {
        this._onMouseWheel(new xi(n));
      };
      this._mouseWheelToDispose.push(L(this._listenOnDomNode, Y.MOUSE_WHEEL, r, { passive: false }));
    }
  }
  _onMouseWheel(e) {
    if (e.browserEvent?.defaultPrevented) return;
    let i = hs.INSTANCE;
    zo && i.acceptStandardWheelEvent(e);
    let r = false;
    if (e.deltaY || e.deltaX) {
      let o2 = e.deltaY * this._options.mouseWheelScrollSensitivity, l = e.deltaX * this._options.mouseWheelScrollSensitivity;
      this._options.scrollPredominantAxis && (this._options.scrollYToX && l + o2 === 0 ? l = o2 = 0 : Math.abs(o2) >= Math.abs(l) ? l = 0 : o2 = 0), this._options.flipAxes && ([o2, l] = [l, o2]);
      let a = !Te && e.browserEvent && e.browserEvent.shiftKey;
      (this._options.scrollYToX || a) && !l && (l = o2, o2 = 0), e.browserEvent && e.browserEvent.altKey && (l = l * this._options.fastScrollSensitivity, o2 = o2 * this._options.fastScrollSensitivity);
      let u = this._scrollable.getFutureScrollPosition(), h2 = {};
      if (o2) {
        let c = Ko * o2, d = u.scrollTop - (c < 0 ? Math.floor(c) : Math.ceil(c));
        this._verticalScrollbar.writeScrollPosition(h2, d);
      }
      if (l) {
        let c = Ko * l, d = u.scrollLeft - (c < 0 ? Math.floor(c) : Math.ceil(c));
        this._horizontalScrollbar.writeScrollPosition(h2, d);
      }
      h2 = this._scrollable.validateScrollPosition(h2), (u.scrollLeft !== h2.scrollLeft || u.scrollTop !== h2.scrollTop) && (zo && this._options.mouseWheelSmoothScroll && i.isPhysicalMouseWheel() ? this._scrollable.setScrollPositionSmooth(h2) : this._scrollable.setScrollPositionNow(h2), r = true);
    }
    let n = r;
    !n && this._options.alwaysConsumeMouseWheel && (n = true), !n && this._options.consumeMouseWheelIfScrollbarIsNeeded && (this._verticalScrollbar.isNeeded() || this._horizontalScrollbar.isNeeded()) && (n = true), n && (e.preventDefault(), e.stopPropagation());
  }
  _onDidScroll(e) {
    this._shouldRender = this._horizontalScrollbar.onDidScroll(e) || this._shouldRender, this._shouldRender = this._verticalScrollbar.onDidScroll(e) || this._shouldRender, this._options.useShadows && (this._shouldRender = true), this._revealOnScroll && this._reveal(), this._options.lazyRender || this._render();
  }
  renderNow() {
    if (!this._options.lazyRender) throw new Error("Please use `lazyRender` together with `renderNow`!");
    this._render();
  }
  _render() {
    if (this._shouldRender && (this._shouldRender = false, this._horizontalScrollbar.render(), this._verticalScrollbar.render(), this._options.useShadows)) {
      let e = this._scrollable.getCurrentScrollPosition(), i = e.scrollTop > 0, r = e.scrollLeft > 0, n = r ? " left" : "", o2 = i ? " top" : "", l = r || i ? " top-left-corner" : "";
      this._leftShadowDomNode.setClassName(`shadow${n}`), this._topShadowDomNode.setClassName(`shadow${o2}`), this._topLeftShadowDomNode.setClassName(`shadow${l}${o2}${n}`);
    }
  }
  _onDragStart() {
    this._isDragging = true, this._reveal();
  }
  _onDragEnd() {
    this._isDragging = false, this._hide();
  }
  _onMouseLeave(e) {
    this._mouseIsOver = false, this._hide();
  }
  _onMouseOver(e) {
    this._mouseIsOver = true, this._reveal();
  }
  _reveal() {
    this._verticalScrollbar.beginReveal(), this._horizontalScrollbar.beginReveal(), this._scheduleHide();
  }
  _hide() {
    !this._mouseIsOver && !this._isDragging && (this._verticalScrollbar.beginHide(), this._horizontalScrollbar.beginHide());
  }
  _scheduleHide() {
    !this._mouseIsOver && !this._isDragging && this._hideTimeout.cancelAndSet(() => this._hide(), Ma);
  }
};
var Kr = class extends ds {
  constructor(t, e, i) {
    super(t, e, i);
  }
  setScrollPosition(t) {
    t.reuseAnimation ? this._scrollable.setScrollPositionSmooth(t, t.reuseAnimation) : this._scrollable.setScrollPositionNow(t);
  }
  getScrollPosition() {
    return this._scrollable.getCurrentScrollPosition();
  }
};
function Pa(s15) {
  let t = { lazyRender: typeof s15.lazyRender < "u" ? s15.lazyRender : false, className: typeof s15.className < "u" ? s15.className : "", useShadows: typeof s15.useShadows < "u" ? s15.useShadows : true, handleMouseWheel: typeof s15.handleMouseWheel < "u" ? s15.handleMouseWheel : true, flipAxes: typeof s15.flipAxes < "u" ? s15.flipAxes : false, consumeMouseWheelIfScrollbarIsNeeded: typeof s15.consumeMouseWheelIfScrollbarIsNeeded < "u" ? s15.consumeMouseWheelIfScrollbarIsNeeded : false, alwaysConsumeMouseWheel: typeof s15.alwaysConsumeMouseWheel < "u" ? s15.alwaysConsumeMouseWheel : false, scrollYToX: typeof s15.scrollYToX < "u" ? s15.scrollYToX : false, mouseWheelScrollSensitivity: typeof s15.mouseWheelScrollSensitivity < "u" ? s15.mouseWheelScrollSensitivity : 1, fastScrollSensitivity: typeof s15.fastScrollSensitivity < "u" ? s15.fastScrollSensitivity : 5, scrollPredominantAxis: typeof s15.scrollPredominantAxis < "u" ? s15.scrollPredominantAxis : true, mouseWheelSmoothScroll: typeof s15.mouseWheelSmoothScroll < "u" ? s15.mouseWheelSmoothScroll : true, arrowSize: typeof s15.arrowSize < "u" ? s15.arrowSize : 11, listenOnDomNode: typeof s15.listenOnDomNode < "u" ? s15.listenOnDomNode : null, horizontal: typeof s15.horizontal < "u" ? s15.horizontal : 1, horizontalScrollbarSize: typeof s15.horizontalScrollbarSize < "u" ? s15.horizontalScrollbarSize : 10, horizontalSliderSize: typeof s15.horizontalSliderSize < "u" ? s15.horizontalSliderSize : 0, horizontalHasArrows: typeof s15.horizontalHasArrows < "u" ? s15.horizontalHasArrows : false, vertical: typeof s15.vertical < "u" ? s15.vertical : 1, verticalScrollbarSize: typeof s15.verticalScrollbarSize < "u" ? s15.verticalScrollbarSize : 10, verticalHasArrows: typeof s15.verticalHasArrows < "u" ? s15.verticalHasArrows : false, verticalSliderSize: typeof s15.verticalSliderSize < "u" ? s15.verticalSliderSize : 0, scrollByPage: typeof s15.scrollByPage < "u" ? s15.scrollByPage : false };
  return t.horizontalSliderSize = typeof s15.horizontalSliderSize < "u" ? s15.horizontalSliderSize : t.horizontalScrollbarSize, t.verticalSliderSize = typeof s15.verticalSliderSize < "u" ? s15.verticalSliderSize : t.verticalScrollbarSize, Te && (t.className += " mac"), t;
}
var zt = class extends D {
  constructor(e, i, r, n, o2, l, a, u) {
    super();
    this._bufferService = r;
    this._optionsService = a;
    this._renderService = u;
    this._onRequestScrollLines = this._register(new v());
    this.onRequestScrollLines = this._onRequestScrollLines.event;
    this._isSyncing = false;
    this._isHandlingScroll = false;
    this._suppressOnScrollHandler = false;
    let h2 = this._register(new Ri({ forceIntegerValues: false, smoothScrollDuration: this._optionsService.rawOptions.smoothScrollDuration, scheduleAtNextAnimationFrame: (c) => mt(n.window, c) }));
    this._register(this._optionsService.onSpecificOptionChange("smoothScrollDuration", () => {
      h2.setSmoothScrollDuration(this._optionsService.rawOptions.smoothScrollDuration);
    })), this._scrollableElement = this._register(new Kr(i, { vertical: 1, horizontal: 2, useShadows: false, mouseWheelSmoothScroll: true, ...this._getChangeOptions() }, h2)), this._register(this._optionsService.onMultipleOptionChange(["scrollSensitivity", "fastScrollSensitivity", "overviewRuler"], () => this._scrollableElement.updateOptions(this._getChangeOptions()))), this._register(o2.onProtocolChange((c) => {
      this._scrollableElement.updateOptions({ handleMouseWheel: !(c & 16) });
    })), this._scrollableElement.setScrollDimensions({ height: 0, scrollHeight: 0 }), this._register($.runAndSubscribe(l.onChangeColors, () => {
      this._scrollableElement.getDomNode().style.backgroundColor = l.colors.background.css;
    })), e.appendChild(this._scrollableElement.getDomNode()), this._register(C(() => this._scrollableElement.getDomNode().remove())), this._styleElement = n.mainDocument.createElement("style"), i.appendChild(this._styleElement), this._register(C(() => this._styleElement.remove())), this._register($.runAndSubscribe(l.onChangeColors, () => {
      this._styleElement.textContent = [".xterm .xterm-scrollable-element > .scrollbar > .slider {", `  background: ${l.colors.scrollbarSliderBackground.css};`, "}", ".xterm .xterm-scrollable-element > .scrollbar > .slider:hover {", `  background: ${l.colors.scrollbarSliderHoverBackground.css};`, "}", ".xterm .xterm-scrollable-element > .scrollbar > .slider.active {", `  background: ${l.colors.scrollbarSliderActiveBackground.css};`, "}"].join(`
`);
    })), this._register(this._bufferService.onResize(() => this.queueSync())), this._register(this._bufferService.buffers.onBufferActivate(() => {
      this._latestYDisp = void 0, this.queueSync();
    })), this._register(this._bufferService.onScroll(() => this._sync())), this._register(this._scrollableElement.onScroll((c) => this._handleScroll(c)));
  }
  scrollLines(e) {
    let i = this._scrollableElement.getScrollPosition();
    this._scrollableElement.setScrollPosition({ reuseAnimation: true, scrollTop: i.scrollTop + e * this._renderService.dimensions.css.cell.height });
  }
  scrollToLine(e, i) {
    i && (this._latestYDisp = e), this._scrollableElement.setScrollPosition({ reuseAnimation: !i, scrollTop: e * this._renderService.dimensions.css.cell.height });
  }
  _getChangeOptions() {
    return { mouseWheelScrollSensitivity: this._optionsService.rawOptions.scrollSensitivity, fastScrollSensitivity: this._optionsService.rawOptions.fastScrollSensitivity, verticalScrollbarSize: this._optionsService.rawOptions.overviewRuler?.width || 14 };
  }
  queueSync(e) {
    e !== void 0 && (this._latestYDisp = e), this._queuedAnimationFrame === void 0 && (this._queuedAnimationFrame = this._renderService.addRefreshCallback(() => {
      this._queuedAnimationFrame = void 0, this._sync(this._latestYDisp);
    }));
  }
  _sync(e = this._bufferService.buffer.ydisp) {
    !this._renderService || this._isSyncing || (this._isSyncing = true, this._suppressOnScrollHandler = true, this._scrollableElement.setScrollDimensions({ height: this._renderService.dimensions.css.canvas.height, scrollHeight: this._renderService.dimensions.css.cell.height * this._bufferService.buffer.lines.length }), this._suppressOnScrollHandler = false, e !== this._latestYDisp && this._scrollableElement.setScrollPosition({ scrollTop: e * this._renderService.dimensions.css.cell.height }), this._isSyncing = false);
  }
  _handleScroll(e) {
    if (!this._renderService || this._isHandlingScroll || this._suppressOnScrollHandler) return;
    this._isHandlingScroll = true;
    let i = Math.round(e.scrollTop / this._renderService.dimensions.css.cell.height), r = i - this._bufferService.buffer.ydisp;
    r !== 0 && (this._latestYDisp = i, this._onRequestScrollLines.fire(r)), this._isHandlingScroll = false;
  }
};
zt = M([S(2, F), S(3, ae), S(4, rr), S(5, Re), S(6, H), S(7, ce)], zt);
var Gt = class extends D {
  constructor(e, i, r, n, o2) {
    super();
    this._screenElement = e;
    this._bufferService = i;
    this._coreBrowserService = r;
    this._decorationService = n;
    this._renderService = o2;
    this._decorationElements = /* @__PURE__ */ new Map();
    this._altBufferIsActive = false;
    this._dimensionsChanged = false;
    this._container = document.createElement("div"), this._container.classList.add("xterm-decoration-container"), this._screenElement.appendChild(this._container), this._register(this._renderService.onRenderedViewportChange(() => this._doRefreshDecorations())), this._register(this._renderService.onDimensionsChange(() => {
      this._dimensionsChanged = true, this._queueRefresh();
    })), this._register(this._coreBrowserService.onDprChange(() => this._queueRefresh())), this._register(this._bufferService.buffers.onBufferActivate(() => {
      this._altBufferIsActive = this._bufferService.buffer === this._bufferService.buffers.alt;
    })), this._register(this._decorationService.onDecorationRegistered(() => this._queueRefresh())), this._register(this._decorationService.onDecorationRemoved((l) => this._removeDecoration(l))), this._register(C(() => {
      this._container.remove(), this._decorationElements.clear();
    }));
  }
  _queueRefresh() {
    this._animationFrame === void 0 && (this._animationFrame = this._renderService.addRefreshCallback(() => {
      this._doRefreshDecorations(), this._animationFrame = void 0;
    }));
  }
  _doRefreshDecorations() {
    for (let e of this._decorationService.decorations) this._renderDecoration(e);
    this._dimensionsChanged = false;
  }
  _renderDecoration(e) {
    this._refreshStyle(e), this._dimensionsChanged && this._refreshXPosition(e);
  }
  _createElement(e) {
    let i = this._coreBrowserService.mainDocument.createElement("div");
    i.classList.add("xterm-decoration"), i.classList.toggle("xterm-decoration-top-layer", e?.options?.layer === "top"), i.style.width = `${Math.round((e.options.width || 1) * this._renderService.dimensions.css.cell.width)}px`, i.style.height = `${(e.options.height || 1) * this._renderService.dimensions.css.cell.height}px`, i.style.top = `${(e.marker.line - this._bufferService.buffers.active.ydisp) * this._renderService.dimensions.css.cell.height}px`, i.style.lineHeight = `${this._renderService.dimensions.css.cell.height}px`;
    let r = e.options.x ?? 0;
    return r && r > this._bufferService.cols && (i.style.display = "none"), this._refreshXPosition(e, i), i;
  }
  _refreshStyle(e) {
    let i = e.marker.line - this._bufferService.buffers.active.ydisp;
    if (i < 0 || i >= this._bufferService.rows) e.element && (e.element.style.display = "none", e.onRenderEmitter.fire(e.element));
    else {
      let r = this._decorationElements.get(e);
      r || (r = this._createElement(e), e.element = r, this._decorationElements.set(e, r), this._container.appendChild(r), e.onDispose(() => {
        this._decorationElements.delete(e), r.remove();
      })), r.style.display = this._altBufferIsActive ? "none" : "block", this._altBufferIsActive || (r.style.width = `${Math.round((e.options.width || 1) * this._renderService.dimensions.css.cell.width)}px`, r.style.height = `${(e.options.height || 1) * this._renderService.dimensions.css.cell.height}px`, r.style.top = `${i * this._renderService.dimensions.css.cell.height}px`, r.style.lineHeight = `${this._renderService.dimensions.css.cell.height}px`), e.onRenderEmitter.fire(r);
    }
  }
  _refreshXPosition(e, i = e.element) {
    if (!i) return;
    let r = e.options.x ?? 0;
    (e.options.anchor || "left") === "right" ? i.style.right = r ? `${r * this._renderService.dimensions.css.cell.width}px` : "" : i.style.left = r ? `${r * this._renderService.dimensions.css.cell.width}px` : "";
  }
  _removeDecoration(e) {
    this._decorationElements.get(e)?.remove(), this._decorationElements.delete(e), e.dispose();
  }
};
Gt = M([S(1, F), S(2, ae), S(3, Be), S(4, ce)], Gt);
var Gr = class {
  constructor() {
    this._zones = [];
    this._zonePool = [];
    this._zonePoolIndex = 0;
    this._linePadding = { full: 0, left: 0, center: 0, right: 0 };
  }
  get zones() {
    return this._zonePool.length = Math.min(this._zonePool.length, this._zones.length), this._zones;
  }
  clear() {
    this._zones.length = 0, this._zonePoolIndex = 0;
  }
  addDecoration(t) {
    if (t.options.overviewRulerOptions) {
      for (let e of this._zones) if (e.color === t.options.overviewRulerOptions.color && e.position === t.options.overviewRulerOptions.position) {
        if (this._lineIntersectsZone(e, t.marker.line)) return;
        if (this._lineAdjacentToZone(e, t.marker.line, t.options.overviewRulerOptions.position)) {
          this._addLineToZone(e, t.marker.line);
          return;
        }
      }
      if (this._zonePoolIndex < this._zonePool.length) {
        this._zonePool[this._zonePoolIndex].color = t.options.overviewRulerOptions.color, this._zonePool[this._zonePoolIndex].position = t.options.overviewRulerOptions.position, this._zonePool[this._zonePoolIndex].startBufferLine = t.marker.line, this._zonePool[this._zonePoolIndex].endBufferLine = t.marker.line, this._zones.push(this._zonePool[this._zonePoolIndex++]);
        return;
      }
      this._zones.push({ color: t.options.overviewRulerOptions.color, position: t.options.overviewRulerOptions.position, startBufferLine: t.marker.line, endBufferLine: t.marker.line }), this._zonePool.push(this._zones[this._zones.length - 1]), this._zonePoolIndex++;
    }
  }
  setPadding(t) {
    this._linePadding = t;
  }
  _lineIntersectsZone(t, e) {
    return e >= t.startBufferLine && e <= t.endBufferLine;
  }
  _lineAdjacentToZone(t, e, i) {
    return e >= t.startBufferLine - this._linePadding[i || "full"] && e <= t.endBufferLine + this._linePadding[i || "full"];
  }
  _addLineToZone(t, e) {
    t.startBufferLine = Math.min(t.startBufferLine, e), t.endBufferLine = Math.max(t.endBufferLine, e);
  }
};
var We = { full: 0, left: 0, center: 0, right: 0 };
var at = { full: 0, left: 0, center: 0, right: 0 };
var Li = { full: 0, left: 0, center: 0, right: 0 };
var bt = class extends D {
  constructor(e, i, r, n, o2, l, a, u) {
    super();
    this._viewportElement = e;
    this._screenElement = i;
    this._bufferService = r;
    this._decorationService = n;
    this._renderService = o2;
    this._optionsService = l;
    this._themeService = a;
    this._coreBrowserService = u;
    this._colorZoneStore = new Gr();
    this._shouldUpdateDimensions = true;
    this._shouldUpdateAnchor = true;
    this._lastKnownBufferLength = 0;
    this._canvas = this._coreBrowserService.mainDocument.createElement("canvas"), this._canvas.classList.add("xterm-decoration-overview-ruler"), this._refreshCanvasDimensions(), this._viewportElement.parentElement?.insertBefore(this._canvas, this._viewportElement), this._register(C(() => this._canvas?.remove()));
    let h2 = this._canvas.getContext("2d");
    if (h2) this._ctx = h2;
    else throw new Error("Ctx cannot be null");
    this._register(this._decorationService.onDecorationRegistered(() => this._queueRefresh(void 0, true))), this._register(this._decorationService.onDecorationRemoved(() => this._queueRefresh(void 0, true))), this._register(this._renderService.onRenderedViewportChange(() => this._queueRefresh())), this._register(this._bufferService.buffers.onBufferActivate(() => {
      this._canvas.style.display = this._bufferService.buffer === this._bufferService.buffers.alt ? "none" : "block";
    })), this._register(this._bufferService.onScroll(() => {
      this._lastKnownBufferLength !== this._bufferService.buffers.normal.lines.length && (this._refreshDrawHeightConstants(), this._refreshColorZonePadding());
    })), this._register(this._renderService.onRender(() => {
      (!this._containerHeight || this._containerHeight !== this._screenElement.clientHeight) && (this._queueRefresh(true), this._containerHeight = this._screenElement.clientHeight);
    })), this._register(this._coreBrowserService.onDprChange(() => this._queueRefresh(true))), this._register(this._optionsService.onSpecificOptionChange("overviewRuler", () => this._queueRefresh(true))), this._register(this._themeService.onChangeColors(() => this._queueRefresh())), this._queueRefresh(true);
  }
  get _width() {
    return this._optionsService.options.overviewRuler?.width || 0;
  }
  _refreshDrawConstants() {
    let e = Math.floor((this._canvas.width - 1) / 3), i = Math.ceil((this._canvas.width - 1) / 3);
    at.full = this._canvas.width, at.left = e, at.center = i, at.right = e, this._refreshDrawHeightConstants(), Li.full = 1, Li.left = 1, Li.center = 1 + at.left, Li.right = 1 + at.left + at.center;
  }
  _refreshDrawHeightConstants() {
    We.full = Math.round(2 * this._coreBrowserService.dpr);
    let e = this._canvas.height / this._bufferService.buffer.lines.length, i = Math.round(Math.max(Math.min(e, 12), 6) * this._coreBrowserService.dpr);
    We.left = i, We.center = i, We.right = i;
  }
  _refreshColorZonePadding() {
    this._colorZoneStore.setPadding({ full: Math.floor(this._bufferService.buffers.active.lines.length / (this._canvas.height - 1) * We.full), left: Math.floor(this._bufferService.buffers.active.lines.length / (this._canvas.height - 1) * We.left), center: Math.floor(this._bufferService.buffers.active.lines.length / (this._canvas.height - 1) * We.center), right: Math.floor(this._bufferService.buffers.active.lines.length / (this._canvas.height - 1) * We.right) }), this._lastKnownBufferLength = this._bufferService.buffers.normal.lines.length;
  }
  _refreshCanvasDimensions() {
    this._canvas.style.width = `${this._width}px`, this._canvas.width = Math.round(this._width * this._coreBrowserService.dpr), this._canvas.style.height = `${this._screenElement.clientHeight}px`, this._canvas.height = Math.round(this._screenElement.clientHeight * this._coreBrowserService.dpr), this._refreshDrawConstants(), this._refreshColorZonePadding();
  }
  _refreshDecorations() {
    this._shouldUpdateDimensions && this._refreshCanvasDimensions(), this._ctx.clearRect(0, 0, this._canvas.width, this._canvas.height), this._colorZoneStore.clear();
    for (let i of this._decorationService.decorations) this._colorZoneStore.addDecoration(i);
    this._ctx.lineWidth = 1, this._renderRulerOutline();
    let e = this._colorZoneStore.zones;
    for (let i of e) i.position !== "full" && this._renderColorZone(i);
    for (let i of e) i.position === "full" && this._renderColorZone(i);
    this._shouldUpdateDimensions = false, this._shouldUpdateAnchor = false;
  }
  _renderRulerOutline() {
    this._ctx.fillStyle = this._themeService.colors.overviewRulerBorder.css, this._ctx.fillRect(0, 0, 1, this._canvas.height), this._optionsService.rawOptions.overviewRuler.showTopBorder && this._ctx.fillRect(1, 0, this._canvas.width - 1, 1), this._optionsService.rawOptions.overviewRuler.showBottomBorder && this._ctx.fillRect(1, this._canvas.height - 1, this._canvas.width - 1, this._canvas.height);
  }
  _renderColorZone(e) {
    this._ctx.fillStyle = e.color, this._ctx.fillRect(Li[e.position || "full"], Math.round((this._canvas.height - 1) * (e.startBufferLine / this._bufferService.buffers.active.lines.length) - We[e.position || "full"] / 2), at[e.position || "full"], Math.round((this._canvas.height - 1) * ((e.endBufferLine - e.startBufferLine) / this._bufferService.buffers.active.lines.length) + We[e.position || "full"]));
  }
  _queueRefresh(e, i) {
    this._shouldUpdateDimensions = e || this._shouldUpdateDimensions, this._shouldUpdateAnchor = i || this._shouldUpdateAnchor, this._animationFrame === void 0 && (this._animationFrame = this._coreBrowserService.window.requestAnimationFrame(() => {
      this._refreshDecorations(), this._animationFrame = void 0;
    }));
  }
};
bt = M([S(2, F), S(3, Be), S(4, ce), S(5, H), S(6, Re), S(7, ae)], bt);
var b;
((E) => (E.NUL = "\0", E.SOH = "", E.STX = "", E.ETX = "", E.EOT = "", E.ENQ = "", E.ACK = "", E.BEL = "\x07", E.BS = "\b", E.HT = "	", E.LF = `
`, E.VT = "\v", E.FF = "\f", E.CR = "\r", E.SO = "", E.SI = "", E.DLE = "", E.DC1 = "", E.DC2 = "", E.DC3 = "", E.DC4 = "", E.NAK = "", E.SYN = "", E.ETB = "", E.CAN = "", E.EM = "", E.SUB = "", E.ESC = "\x1B", E.FS = "", E.GS = "", E.RS = "", E.US = "", E.SP = " ", E.DEL = "\x7F"))(b || (b = {}));
var Ai;
((g) => (g.PAD = "\x80", g.HOP = "\x81", g.BPH = "\x82", g.NBH = "\x83", g.IND = "\x84", g.NEL = "\x85", g.SSA = "\x86", g.ESA = "\x87", g.HTS = "\x88", g.HTJ = "\x89", g.VTS = "\x8A", g.PLD = "\x8B", g.PLU = "\x8C", g.RI = "\x8D", g.SS2 = "\x8E", g.SS3 = "\x8F", g.DCS = "\x90", g.PU1 = "\x91", g.PU2 = "\x92", g.STS = "\x93", g.CCH = "\x94", g.MW = "\x95", g.SPA = "\x96", g.EPA = "\x97", g.SOS = "\x98", g.SGCI = "\x99", g.SCI = "\x9A", g.CSI = "\x9B", g.ST = "\x9C", g.OSC = "\x9D", g.PM = "\x9E", g.APC = "\x9F"))(Ai || (Ai = {}));
var fs;
((t) => t.ST = `${b.ESC}\\`)(fs || (fs = {}));
var $t = class {
  constructor(t, e, i, r, n, o2) {
    this._textarea = t;
    this._compositionView = e;
    this._bufferService = i;
    this._optionsService = r;
    this._coreService = n;
    this._renderService = o2;
    this._isComposing = false, this._isSendingComposition = false, this._compositionPosition = { start: 0, end: 0 }, this._dataAlreadySent = "";
  }
  get isComposing() {
    return this._isComposing;
  }
  compositionstart() {
    this._isComposing = true, this._compositionPosition.start = this._textarea.value.length, this._compositionView.textContent = "", this._dataAlreadySent = "", this._compositionView.classList.add("active");
  }
  compositionupdate(t) {
    this._compositionView.textContent = t.data, this.updateCompositionElements(), setTimeout(() => {
      this._compositionPosition.end = this._textarea.value.length;
    }, 0);
  }
  compositionend() {
    this._finalizeComposition(true);
  }
  keydown(t) {
    if (this._isComposing || this._isSendingComposition) {
      if (t.keyCode === 20 || t.keyCode === 229 || t.keyCode === 16 || t.keyCode === 17 || t.keyCode === 18) return false;
      this._finalizeComposition(false);
    }
    return t.keyCode === 229 ? (this._handleAnyTextareaChanges(), false) : true;
  }
  _finalizeComposition(t) {
    if (this._compositionView.classList.remove("active"), this._isComposing = false, t) {
      let e = { start: this._compositionPosition.start, end: this._compositionPosition.end };
      this._isSendingComposition = true, setTimeout(() => {
        if (this._isSendingComposition) {
          this._isSendingComposition = false;
          let i;
          e.start += this._dataAlreadySent.length, this._isComposing ? i = this._textarea.value.substring(e.start, this._compositionPosition.start) : i = this._textarea.value.substring(e.start), i.length > 0 && this._coreService.triggerDataEvent(i, true);
        }
      }, 0);
    } else {
      this._isSendingComposition = false;
      let e = this._textarea.value.substring(this._compositionPosition.start, this._compositionPosition.end);
      this._coreService.triggerDataEvent(e, true);
    }
  }
  _handleAnyTextareaChanges() {
    let t = this._textarea.value;
    setTimeout(() => {
      if (!this._isComposing) {
        let e = this._textarea.value, i = e.replace(t, "");
        this._dataAlreadySent = i, e.length > t.length ? this._coreService.triggerDataEvent(i, true) : e.length < t.length ? this._coreService.triggerDataEvent(`${b.DEL}`, true) : e.length === t.length && e !== t && this._coreService.triggerDataEvent(e, true);
      }
    }, 0);
  }
  updateCompositionElements(t) {
    if (this._isComposing) {
      if (this._bufferService.buffer.isCursorInViewport) {
        let e = Math.min(this._bufferService.buffer.x, this._bufferService.cols - 1), i = this._renderService.dimensions.css.cell.height, r = this._bufferService.buffer.y * this._renderService.dimensions.css.cell.height, n = e * this._renderService.dimensions.css.cell.width;
        this._compositionView.style.left = n + "px", this._compositionView.style.top = r + "px", this._compositionView.style.height = i + "px", this._compositionView.style.lineHeight = i + "px", this._compositionView.style.fontFamily = this._optionsService.rawOptions.fontFamily, this._compositionView.style.fontSize = this._optionsService.rawOptions.fontSize + "px";
        let o2 = this._compositionView.getBoundingClientRect();
        this._textarea.style.left = n + "px", this._textarea.style.top = r + "px", this._textarea.style.width = Math.max(o2.width, 1) + "px", this._textarea.style.height = Math.max(o2.height, 1) + "px", this._textarea.style.lineHeight = o2.height + "px";
      }
      t || setTimeout(() => this.updateCompositionElements(true), 0);
    }
  }
};
$t = M([S(2, F), S(3, H), S(4, ge), S(5, ce)], $t);
var ue = 0;
var he = 0;
var de = 0;
var J = 0;
var ps = { css: "#00000000", rgba: 0 };
var j;
((i) => {
  function s15(r, n, o2, l) {
    return l !== void 0 ? `#${vt(r)}${vt(n)}${vt(o2)}${vt(l)}` : `#${vt(r)}${vt(n)}${vt(o2)}`;
  }
  i.toCss = s15;
  function t(r, n, o2, l = 255) {
    return (r << 24 | n << 16 | o2 << 8 | l) >>> 0;
  }
  i.toRgba = t;
  function e(r, n, o2, l) {
    return { css: i.toCss(r, n, o2, l), rgba: i.toRgba(r, n, o2, l) };
  }
  i.toColor = e;
})(j || (j = {}));
var U;
((l) => {
  function s15(a, u) {
    if (J = (u.rgba & 255) / 255, J === 1) return { css: u.css, rgba: u.rgba };
    let h2 = u.rgba >> 24 & 255, c = u.rgba >> 16 & 255, d = u.rgba >> 8 & 255, _2 = a.rgba >> 24 & 255, p = a.rgba >> 16 & 255, m = a.rgba >> 8 & 255;
    ue = _2 + Math.round((h2 - _2) * J), he = p + Math.round((c - p) * J), de = m + Math.round((d - m) * J);
    let f = j.toCss(ue, he, de), A = j.toRgba(ue, he, de);
    return { css: f, rgba: A };
  }
  l.blend = s15;
  function t(a) {
    return (a.rgba & 255) === 255;
  }
  l.isOpaque = t;
  function e(a, u, h2) {
    let c = $r.ensureContrastRatio(a.rgba, u.rgba, h2);
    if (c) return j.toColor(c >> 24 & 255, c >> 16 & 255, c >> 8 & 255);
  }
  l.ensureContrastRatio = e;
  function i(a) {
    let u = (a.rgba | 255) >>> 0;
    return [ue, he, de] = $r.toChannels(u), { css: j.toCss(ue, he, de), rgba: u };
  }
  l.opaque = i;
  function r(a, u) {
    return J = Math.round(u * 255), [ue, he, de] = $r.toChannels(a.rgba), { css: j.toCss(ue, he, de, J), rgba: j.toRgba(ue, he, de, J) };
  }
  l.opacity = r;
  function n(a, u) {
    return J = a.rgba & 255, r(a, J * u / 255);
  }
  l.multiplyOpacity = n;
  function o2(a) {
    return [a.rgba >> 24 & 255, a.rgba >> 16 & 255, a.rgba >> 8 & 255];
  }
  l.toColorRGB = o2;
})(U || (U = {}));
var z;
((i) => {
  let s15, t;
  try {
    let r = document.createElement("canvas");
    r.width = 1, r.height = 1;
    let n = r.getContext("2d", { willReadFrequently: true });
    n && (s15 = n, s15.globalCompositeOperation = "copy", t = s15.createLinearGradient(0, 0, 1, 1));
  } catch {
  }
  function e(r) {
    if (r.match(/#[\da-f]{3,8}/i)) switch (r.length) {
      case 4:
        return ue = parseInt(r.slice(1, 2).repeat(2), 16), he = parseInt(r.slice(2, 3).repeat(2), 16), de = parseInt(r.slice(3, 4).repeat(2), 16), j.toColor(ue, he, de);
      case 5:
        return ue = parseInt(r.slice(1, 2).repeat(2), 16), he = parseInt(r.slice(2, 3).repeat(2), 16), de = parseInt(r.slice(3, 4).repeat(2), 16), J = parseInt(r.slice(4, 5).repeat(2), 16), j.toColor(ue, he, de, J);
      case 7:
        return { css: r, rgba: (parseInt(r.slice(1), 16) << 8 | 255) >>> 0 };
      case 9:
        return { css: r, rgba: parseInt(r.slice(1), 16) >>> 0 };
    }
    let n = r.match(/rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(,\s*(0|1|\d?\.(\d+))\s*)?\)/);
    if (n) return ue = parseInt(n[1]), he = parseInt(n[2]), de = parseInt(n[3]), J = Math.round((n[5] === void 0 ? 1 : parseFloat(n[5])) * 255), j.toColor(ue, he, de, J);
    if (!s15 || !t) throw new Error("css.toColor: Unsupported css format");
    if (s15.fillStyle = t, s15.fillStyle = r, typeof s15.fillStyle != "string") throw new Error("css.toColor: Unsupported css format");
    if (s15.fillRect(0, 0, 1, 1), [ue, he, de, J] = s15.getImageData(0, 0, 1, 1).data, J !== 255) throw new Error("css.toColor: Unsupported css format");
    return { rgba: j.toRgba(ue, he, de, J), css: r };
  }
  i.toColor = e;
})(z || (z = {}));
var ve;
((e) => {
  function s15(i) {
    return t(i >> 16 & 255, i >> 8 & 255, i & 255);
  }
  e.relativeLuminance = s15;
  function t(i, r, n) {
    let o2 = i / 255, l = r / 255, a = n / 255, u = o2 <= 0.03928 ? o2 / 12.92 : Math.pow((o2 + 0.055) / 1.055, 2.4), h2 = l <= 0.03928 ? l / 12.92 : Math.pow((l + 0.055) / 1.055, 2.4), c = a <= 0.03928 ? a / 12.92 : Math.pow((a + 0.055) / 1.055, 2.4);
    return u * 0.2126 + h2 * 0.7152 + c * 0.0722;
  }
  e.relativeLuminance2 = t;
})(ve || (ve = {}));
var $r;
((n) => {
  function s15(o2, l) {
    if (J = (l & 255) / 255, J === 1) return l;
    let a = l >> 24 & 255, u = l >> 16 & 255, h2 = l >> 8 & 255, c = o2 >> 24 & 255, d = o2 >> 16 & 255, _2 = o2 >> 8 & 255;
    return ue = c + Math.round((a - c) * J), he = d + Math.round((u - d) * J), de = _2 + Math.round((h2 - _2) * J), j.toRgba(ue, he, de);
  }
  n.blend = s15;
  function t(o2, l, a) {
    let u = ve.relativeLuminance(o2 >> 8), h2 = ve.relativeLuminance(l >> 8);
    if (Xe(u, h2) < a) {
      if (h2 < u) {
        let p = e(o2, l, a), m = Xe(u, ve.relativeLuminance(p >> 8));
        if (m < a) {
          let f = i(o2, l, a), A = Xe(u, ve.relativeLuminance(f >> 8));
          return m > A ? p : f;
        }
        return p;
      }
      let d = i(o2, l, a), _2 = Xe(u, ve.relativeLuminance(d >> 8));
      if (_2 < a) {
        let p = e(o2, l, a), m = Xe(u, ve.relativeLuminance(p >> 8));
        return _2 > m ? d : p;
      }
      return d;
    }
  }
  n.ensureContrastRatio = t;
  function e(o2, l, a) {
    let u = o2 >> 24 & 255, h2 = o2 >> 16 & 255, c = o2 >> 8 & 255, d = l >> 24 & 255, _2 = l >> 16 & 255, p = l >> 8 & 255, m = Xe(ve.relativeLuminance2(d, _2, p), ve.relativeLuminance2(u, h2, c));
    for (; m < a && (d > 0 || _2 > 0 || p > 0); ) d -= Math.max(0, Math.ceil(d * 0.1)), _2 -= Math.max(0, Math.ceil(_2 * 0.1)), p -= Math.max(0, Math.ceil(p * 0.1)), m = Xe(ve.relativeLuminance2(d, _2, p), ve.relativeLuminance2(u, h2, c));
    return (d << 24 | _2 << 16 | p << 8 | 255) >>> 0;
  }
  n.reduceLuminance = e;
  function i(o2, l, a) {
    let u = o2 >> 24 & 255, h2 = o2 >> 16 & 255, c = o2 >> 8 & 255, d = l >> 24 & 255, _2 = l >> 16 & 255, p = l >> 8 & 255, m = Xe(ve.relativeLuminance2(d, _2, p), ve.relativeLuminance2(u, h2, c));
    for (; m < a && (d < 255 || _2 < 255 || p < 255); ) d = Math.min(255, d + Math.ceil((255 - d) * 0.1)), _2 = Math.min(255, _2 + Math.ceil((255 - _2) * 0.1)), p = Math.min(255, p + Math.ceil((255 - p) * 0.1)), m = Xe(ve.relativeLuminance2(d, _2, p), ve.relativeLuminance2(u, h2, c));
    return (d << 24 | _2 << 16 | p << 8 | 255) >>> 0;
  }
  n.increaseLuminance = i;
  function r(o2) {
    return [o2 >> 24 & 255, o2 >> 16 & 255, o2 >> 8 & 255, o2 & 255];
  }
  n.toChannels = r;
})($r || ($r = {}));
function vt(s15) {
  let t = s15.toString(16);
  return t.length < 2 ? "0" + t : t;
}
function Xe(s15, t) {
  return s15 < t ? (t + 0.05) / (s15 + 0.05) : (s15 + 0.05) / (t + 0.05);
}
var Vr = class extends De {
  constructor(e, i, r) {
    super();
    this.content = 0;
    this.combinedData = "";
    this.fg = e.fg, this.bg = e.bg, this.combinedData = i, this._width = r;
  }
  isCombined() {
    return 2097152;
  }
  getWidth() {
    return this._width;
  }
  getChars() {
    return this.combinedData;
  }
  getCode() {
    return 2097151;
  }
  setFromCharData(e) {
    throw new Error("not implemented");
  }
  getAsCharData() {
    return [this.fg, this.getChars(), this.getWidth(), this.getCode()];
  }
};
var ct = class {
  constructor(t) {
    this._bufferService = t;
    this._characterJoiners = [];
    this._nextCharacterJoinerId = 0;
    this._workCell = new q();
  }
  register(t) {
    let e = { id: this._nextCharacterJoinerId++, handler: t };
    return this._characterJoiners.push(e), e.id;
  }
  deregister(t) {
    for (let e = 0; e < this._characterJoiners.length; e++) if (this._characterJoiners[e].id === t) return this._characterJoiners.splice(e, 1), true;
    return false;
  }
  getJoinedCharacters(t) {
    if (this._characterJoiners.length === 0) return [];
    let e = this._bufferService.buffer.lines.get(t);
    if (!e || e.length === 0) return [];
    let i = [], r = e.translateToString(true), n = 0, o2 = 0, l = 0, a = e.getFg(0), u = e.getBg(0);
    for (let h2 = 0; h2 < e.getTrimmedLength(); h2++) if (e.loadCell(h2, this._workCell), this._workCell.getWidth() !== 0) {
      if (this._workCell.fg !== a || this._workCell.bg !== u) {
        if (h2 - n > 1) {
          let c = this._getJoinedRanges(r, l, o2, e, n);
          for (let d = 0; d < c.length; d++) i.push(c[d]);
        }
        n = h2, l = o2, a = this._workCell.fg, u = this._workCell.bg;
      }
      o2 += this._workCell.getChars().length || we.length;
    }
    if (this._bufferService.cols - n > 1) {
      let h2 = this._getJoinedRanges(r, l, o2, e, n);
      for (let c = 0; c < h2.length; c++) i.push(h2[c]);
    }
    return i;
  }
  _getJoinedRanges(t, e, i, r, n) {
    let o2 = t.substring(e, i), l = [];
    try {
      l = this._characterJoiners[0].handler(o2);
    } catch (a) {
      console.error(a);
    }
    for (let a = 1; a < this._characterJoiners.length; a++) try {
      let u = this._characterJoiners[a].handler(o2);
      for (let h2 = 0; h2 < u.length; h2++) ct._mergeRanges(l, u[h2]);
    } catch (u) {
      console.error(u);
    }
    return this._stringRangesToCellRanges(l, r, n), l;
  }
  _stringRangesToCellRanges(t, e, i) {
    let r = 0, n = false, o2 = 0, l = t[r];
    if (l) {
      for (let a = i; a < this._bufferService.cols; a++) {
        let u = e.getWidth(a), h2 = e.getString(a).length || we.length;
        if (u !== 0) {
          if (!n && l[0] <= o2 && (l[0] = a, n = true), l[1] <= o2) {
            if (l[1] = a, l = t[++r], !l) break;
            l[0] <= o2 ? (l[0] = a, n = true) : n = false;
          }
          o2 += h2;
        }
      }
      l && (l[1] = this._bufferService.cols);
    }
  }
  static _mergeRanges(t, e) {
    let i = false;
    for (let r = 0; r < t.length; r++) {
      let n = t[r];
      if (i) {
        if (e[1] <= n[0]) return t[r - 1][1] = e[1], t;
        if (e[1] <= n[1]) return t[r - 1][1] = Math.max(e[1], n[1]), t.splice(r, 1), t;
        t.splice(r, 1), r--;
      } else {
        if (e[1] <= n[0]) return t.splice(r, 0, e), t;
        if (e[1] <= n[1]) return n[0] = Math.min(e[0], n[0]), t;
        e[0] < n[1] && (n[0] = Math.min(e[0], n[0]), i = true);
        continue;
      }
    }
    return i ? t[t.length - 1][1] = e[1] : t.push(e), t;
  }
};
ct = M([S(0, F)], ct);
function Oa(s15) {
  return 57508 <= s15 && s15 <= 57558;
}
function Ba(s15) {
  return 9472 <= s15 && s15 <= 9631;
}
function $o(s15) {
  return Oa(s15) || Ba(s15);
}
function Vo() {
  return { css: { canvas: qr(), cell: qr() }, device: { canvas: qr(), cell: qr(), char: { width: 0, height: 0, left: 0, top: 0 } } };
}
function qr() {
  return { width: 0, height: 0 };
}
var Vt = class {
  constructor(t, e, i, r, n, o2, l) {
    this._document = t;
    this._characterJoinerService = e;
    this._optionsService = i;
    this._coreBrowserService = r;
    this._coreService = n;
    this._decorationService = o2;
    this._themeService = l;
    this._workCell = new q();
    this._columnSelectMode = false;
    this.defaultSpacing = 0;
  }
  handleSelectionChanged(t, e, i) {
    this._selectionStart = t, this._selectionEnd = e, this._columnSelectMode = i;
  }
  createRow(t, e, i, r, n, o2, l, a, u, h2, c) {
    let d = [], _2 = this._characterJoinerService.getJoinedCharacters(e), p = this._themeService.colors, m = t.getNoBgTrimmedLength();
    i && m < o2 + 1 && (m = o2 + 1);
    let f, A = 0, R = "", O = 0, I = 0, k = 0, P = 0, oe = false, Me = 0, Pe = false, Ke = 0, di = 0, V = [], Qe = h2 !== -1 && c !== -1;
    for (let y = 0; y < m; y++) {
      t.loadCell(y, this._workCell);
      let T = this._workCell.getWidth();
      if (T === 0) continue;
      let g = false, w = y >= di, E = y, x = this._workCell;
      if (_2.length > 0 && y === _2[0][0] && w) {
        let W = _2.shift(), An = this._isCellInSelection(W[0], e);
        for (O = W[0] + 1; O < W[1]; O++) w && (w = An === this._isCellInSelection(O, e));
        w && (w = !i || o2 < W[0] || o2 >= W[1]), w ? (g = true, x = new Vr(this._workCell, t.translateToString(true, W[0], W[1]), W[1] - W[0]), E = W[1] - 1, T = x.getWidth()) : di = W[1];
      }
      let N = this._isCellInSelection(y, e), Z = i && y === o2, te = Qe && y >= h2 && y <= c, Oe = false;
      this._decorationService.forEachDecorationAtCell(y, e, void 0, (W) => {
        Oe = true;
      });
      let ze = x.getChars() || we;
      if (ze === " " && (x.isUnderline() || x.isOverline()) && (ze = "\xA0"), Ke = T * a - u.get(ze, x.isBold(), x.isItalic()), !f) f = this._document.createElement("span");
      else if (A && (N && Pe || !N && !Pe && x.bg === I) && (N && Pe && p.selectionForeground || x.fg === k) && x.extended.ext === P && te === oe && Ke === Me && !Z && !g && !Oe && w) {
        x.isInvisible() ? R += we : R += ze, A++;
        continue;
      } else A && (f.textContent = R), f = this._document.createElement("span"), A = 0, R = "";
      if (I = x.bg, k = x.fg, P = x.extended.ext, oe = te, Me = Ke, Pe = N, g && o2 >= y && o2 <= E && (o2 = y), !this._coreService.isCursorHidden && Z && this._coreService.isCursorInitialized) {
        if (V.push("xterm-cursor"), this._coreBrowserService.isFocused) l && V.push("xterm-cursor-blink"), V.push(r === "bar" ? "xterm-cursor-bar" : r === "underline" ? "xterm-cursor-underline" : "xterm-cursor-block");
        else if (n) switch (n) {
          case "outline":
            V.push("xterm-cursor-outline");
            break;
          case "block":
            V.push("xterm-cursor-block");
            break;
          case "bar":
            V.push("xterm-cursor-bar");
            break;
          case "underline":
            V.push("xterm-cursor-underline");
            break;
          default:
            break;
        }
      }
      if (x.isBold() && V.push("xterm-bold"), x.isItalic() && V.push("xterm-italic"), x.isDim() && V.push("xterm-dim"), x.isInvisible() ? R = we : R = x.getChars() || we, x.isUnderline() && (V.push(`xterm-underline-${x.extended.underlineStyle}`), R === " " && (R = "\xA0"), !x.isUnderlineColorDefault())) if (x.isUnderlineColorRGB()) f.style.textDecorationColor = `rgb(${De.toColorRGB(x.getUnderlineColor()).join(",")})`;
      else {
        let W = x.getUnderlineColor();
        this._optionsService.rawOptions.drawBoldTextInBrightColors && x.isBold() && W < 8 && (W += 8), f.style.textDecorationColor = p.ansi[W].css;
      }
      x.isOverline() && (V.push("xterm-overline"), R === " " && (R = "\xA0")), x.isStrikethrough() && V.push("xterm-strikethrough"), te && (f.style.textDecoration = "underline");
      let le = x.getFgColor(), et = x.getFgColorMode(), me = x.getBgColor(), ht = x.getBgColorMode(), fi = !!x.isInverse();
      if (fi) {
        let W = le;
        le = me, me = W;
        let An = et;
        et = ht, ht = An;
      }
      let tt, Qi, pi = false;
      this._decorationService.forEachDecorationAtCell(y, e, void 0, (W) => {
        W.options.layer !== "top" && pi || (W.backgroundColorRGB && (ht = 50331648, me = W.backgroundColorRGB.rgba >> 8 & 16777215, tt = W.backgroundColorRGB), W.foregroundColorRGB && (et = 50331648, le = W.foregroundColorRGB.rgba >> 8 & 16777215, Qi = W.foregroundColorRGB), pi = W.options.layer === "top");
      }), !pi && N && (tt = this._coreBrowserService.isFocused ? p.selectionBackgroundOpaque : p.selectionInactiveBackgroundOpaque, me = tt.rgba >> 8 & 16777215, ht = 50331648, pi = true, p.selectionForeground && (et = 50331648, le = p.selectionForeground.rgba >> 8 & 16777215, Qi = p.selectionForeground)), pi && V.push("xterm-decoration-top");
      let it;
      switch (ht) {
        case 16777216:
        case 33554432:
          it = p.ansi[me], V.push(`xterm-bg-${me}`);
          break;
        case 50331648:
          it = j.toColor(me >> 16, me >> 8 & 255, me & 255), this._addStyle(f, `background-color:#${qo((me >>> 0).toString(16), "0", 6)}`);
          break;
        case 0:
        default:
          fi ? (it = p.foreground, V.push(`xterm-bg-${257}`)) : it = p.background;
      }
      switch (tt || x.isDim() && (tt = U.multiplyOpacity(it, 0.5)), et) {
        case 16777216:
        case 33554432:
          x.isBold() && le < 8 && this._optionsService.rawOptions.drawBoldTextInBrightColors && (le += 8), this._applyMinimumContrast(f, it, p.ansi[le], x, tt, void 0) || V.push(`xterm-fg-${le}`);
          break;
        case 50331648:
          let W = j.toColor(le >> 16 & 255, le >> 8 & 255, le & 255);
          this._applyMinimumContrast(f, it, W, x, tt, Qi) || this._addStyle(f, `color:#${qo(le.toString(16), "0", 6)}`);
          break;
        case 0:
        default:
          this._applyMinimumContrast(f, it, p.foreground, x, tt, Qi) || fi && V.push(`xterm-fg-${257}`);
      }
      V.length && (f.className = V.join(" "), V.length = 0), !Z && !g && !Oe && w ? A++ : f.textContent = R, Ke !== this.defaultSpacing && (f.style.letterSpacing = `${Ke}px`), d.push(f), y = E;
    }
    return f && A && (f.textContent = R), d;
  }
  _applyMinimumContrast(t, e, i, r, n, o2) {
    if (this._optionsService.rawOptions.minimumContrastRatio === 1 || $o(r.getCode())) return false;
    let l = this._getContrastCache(r), a;
    if (!n && !o2 && (a = l.getColor(e.rgba, i.rgba)), a === void 0) {
      let u = this._optionsService.rawOptions.minimumContrastRatio / (r.isDim() ? 2 : 1);
      a = U.ensureContrastRatio(n || e, o2 || i, u), l.setColor((n || e).rgba, (o2 || i).rgba, a ?? null);
    }
    return a ? (this._addStyle(t, `color:${a.css}`), true) : false;
  }
  _getContrastCache(t) {
    return t.isDim() ? this._themeService.colors.halfContrastCache : this._themeService.colors.contrastCache;
  }
  _addStyle(t, e) {
    t.setAttribute("style", `${t.getAttribute("style") || ""}${e};`);
  }
  _isCellInSelection(t, e) {
    let i = this._selectionStart, r = this._selectionEnd;
    return !i || !r ? false : this._columnSelectMode ? i[0] <= r[0] ? t >= i[0] && e >= i[1] && t < r[0] && e <= r[1] : t < i[0] && e >= i[1] && t >= r[0] && e <= r[1] : e > i[1] && e < r[1] || i[1] === r[1] && e === i[1] && t >= i[0] && t < r[0] || i[1] < r[1] && e === r[1] && t < r[0] || i[1] < r[1] && e === i[1] && t >= i[0];
  }
};
Vt = M([S(1, or), S(2, H), S(3, ae), S(4, ge), S(5, Be), S(6, Re)], Vt);
function qo(s15, t, e) {
  for (; s15.length < e; ) s15 = t + s15;
  return s15;
}
var Yr = class {
  constructor(t, e) {
    this._flat = new Float32Array(256);
    this._font = "";
    this._fontSize = 0;
    this._weight = "normal";
    this._weightBold = "bold";
    this._measureElements = [];
    this._container = t.createElement("div"), this._container.classList.add("xterm-width-cache-measure-container"), this._container.setAttribute("aria-hidden", "true"), this._container.style.whiteSpace = "pre", this._container.style.fontKerning = "none";
    let i = t.createElement("span");
    i.classList.add("xterm-char-measure-element");
    let r = t.createElement("span");
    r.classList.add("xterm-char-measure-element"), r.style.fontWeight = "bold";
    let n = t.createElement("span");
    n.classList.add("xterm-char-measure-element"), n.style.fontStyle = "italic";
    let o2 = t.createElement("span");
    o2.classList.add("xterm-char-measure-element"), o2.style.fontWeight = "bold", o2.style.fontStyle = "italic", this._measureElements = [i, r, n, o2], this._container.appendChild(i), this._container.appendChild(r), this._container.appendChild(n), this._container.appendChild(o2), e.appendChild(this._container), this.clear();
  }
  dispose() {
    this._container.remove(), this._measureElements.length = 0, this._holey = void 0;
  }
  clear() {
    this._flat.fill(-9999), this._holey = /* @__PURE__ */ new Map();
  }
  setFont(t, e, i, r) {
    t === this._font && e === this._fontSize && i === this._weight && r === this._weightBold || (this._font = t, this._fontSize = e, this._weight = i, this._weightBold = r, this._container.style.fontFamily = this._font, this._container.style.fontSize = `${this._fontSize}px`, this._measureElements[0].style.fontWeight = `${i}`, this._measureElements[1].style.fontWeight = `${r}`, this._measureElements[2].style.fontWeight = `${i}`, this._measureElements[3].style.fontWeight = `${r}`, this.clear());
  }
  get(t, e, i) {
    let r = 0;
    if (!e && !i && t.length === 1 && (r = t.charCodeAt(0)) < 256) {
      if (this._flat[r] !== -9999) return this._flat[r];
      let l = this._measure(t, 0);
      return l > 0 && (this._flat[r] = l), l;
    }
    let n = t;
    e && (n += "B"), i && (n += "I");
    let o2 = this._holey.get(n);
    if (o2 === void 0) {
      let l = 0;
      e && (l |= 1), i && (l |= 2), o2 = this._measure(t, l), o2 > 0 && this._holey.set(n, o2);
    }
    return o2;
  }
  _measure(t, e) {
    let i = this._measureElements[e];
    return i.textContent = t.repeat(32), i.offsetWidth / 32;
  }
};
var ms = class {
  constructor() {
    this.clear();
  }
  clear() {
    this.hasSelection = false, this.columnSelectMode = false, this.viewportStartRow = 0, this.viewportEndRow = 0, this.viewportCappedStartRow = 0, this.viewportCappedEndRow = 0, this.startCol = 0, this.endCol = 0, this.selectionStart = void 0, this.selectionEnd = void 0;
  }
  update(t, e, i, r = false) {
    if (this.selectionStart = e, this.selectionEnd = i, !e || !i || e[0] === i[0] && e[1] === i[1]) {
      this.clear();
      return;
    }
    let n = t.buffers.active.ydisp, o2 = e[1] - n, l = i[1] - n, a = Math.max(o2, 0), u = Math.min(l, t.rows - 1);
    if (a >= t.rows || u < 0) {
      this.clear();
      return;
    }
    this.hasSelection = true, this.columnSelectMode = r, this.viewportStartRow = o2, this.viewportEndRow = l, this.viewportCappedStartRow = a, this.viewportCappedEndRow = u, this.startCol = e[0], this.endCol = i[0];
  }
  isCellSelected(t, e, i) {
    return this.hasSelection ? (i -= t.buffer.active.viewportY, this.columnSelectMode ? this.startCol <= this.endCol ? e >= this.startCol && i >= this.viewportCappedStartRow && e < this.endCol && i <= this.viewportCappedEndRow : e < this.startCol && i >= this.viewportCappedStartRow && e >= this.endCol && i <= this.viewportCappedEndRow : i > this.viewportStartRow && i < this.viewportEndRow || this.viewportStartRow === this.viewportEndRow && i === this.viewportStartRow && e >= this.startCol && e < this.endCol || this.viewportStartRow < this.viewportEndRow && i === this.viewportEndRow && e < this.endCol || this.viewportStartRow < this.viewportEndRow && i === this.viewportStartRow && e >= this.startCol) : false;
  }
};
function Yo() {
  return new ms();
}
var _s = "xterm-dom-renderer-owner-";
var Le = "xterm-rows";
var jr = "xterm-fg-";
var jo = "xterm-bg-";
var ki = "xterm-focus";
var Xr = "xterm-selection";
var Na = 1;
var Yt = class extends D {
  constructor(e, i, r, n, o2, l, a, u, h2, c, d, _2, p, m) {
    super();
    this._terminal = e;
    this._document = i;
    this._element = r;
    this._screenElement = n;
    this._viewportElement = o2;
    this._helperContainer = l;
    this._linkifier2 = a;
    this._charSizeService = h2;
    this._optionsService = c;
    this._bufferService = d;
    this._coreService = _2;
    this._coreBrowserService = p;
    this._themeService = m;
    this._terminalClass = Na++;
    this._rowElements = [];
    this._selectionRenderModel = Yo();
    this.onRequestRedraw = this._register(new v()).event;
    this._rowContainer = this._document.createElement("div"), this._rowContainer.classList.add(Le), this._rowContainer.style.lineHeight = "normal", this._rowContainer.setAttribute("aria-hidden", "true"), this._refreshRowElements(this._bufferService.cols, this._bufferService.rows), this._selectionContainer = this._document.createElement("div"), this._selectionContainer.classList.add(Xr), this._selectionContainer.setAttribute("aria-hidden", "true"), this.dimensions = Vo(), this._updateDimensions(), this._register(this._optionsService.onOptionChange(() => this._handleOptionsChanged())), this._register(this._themeService.onChangeColors((f) => this._injectCss(f))), this._injectCss(this._themeService.colors), this._rowFactory = u.createInstance(Vt, document), this._element.classList.add(_s + this._terminalClass), this._screenElement.appendChild(this._rowContainer), this._screenElement.appendChild(this._selectionContainer), this._register(this._linkifier2.onShowLinkUnderline((f) => this._handleLinkHover(f))), this._register(this._linkifier2.onHideLinkUnderline((f) => this._handleLinkLeave(f))), this._register(C(() => {
      this._element.classList.remove(_s + this._terminalClass), this._rowContainer.remove(), this._selectionContainer.remove(), this._widthCache.dispose(), this._themeStyleElement.remove(), this._dimensionsStyleElement.remove();
    })), this._widthCache = new Yr(this._document, this._helperContainer), this._widthCache.setFont(this._optionsService.rawOptions.fontFamily, this._optionsService.rawOptions.fontSize, this._optionsService.rawOptions.fontWeight, this._optionsService.rawOptions.fontWeightBold), this._setDefaultSpacing();
  }
  _updateDimensions() {
    let e = this._coreBrowserService.dpr;
    this.dimensions.device.char.width = this._charSizeService.width * e, this.dimensions.device.char.height = Math.ceil(this._charSizeService.height * e), this.dimensions.device.cell.width = this.dimensions.device.char.width + Math.round(this._optionsService.rawOptions.letterSpacing), this.dimensions.device.cell.height = Math.floor(this.dimensions.device.char.height * this._optionsService.rawOptions.lineHeight), this.dimensions.device.char.left = 0, this.dimensions.device.char.top = 0, this.dimensions.device.canvas.width = this.dimensions.device.cell.width * this._bufferService.cols, this.dimensions.device.canvas.height = this.dimensions.device.cell.height * this._bufferService.rows, this.dimensions.css.canvas.width = Math.round(this.dimensions.device.canvas.width / e), this.dimensions.css.canvas.height = Math.round(this.dimensions.device.canvas.height / e), this.dimensions.css.cell.width = this.dimensions.css.canvas.width / this._bufferService.cols, this.dimensions.css.cell.height = this.dimensions.css.canvas.height / this._bufferService.rows;
    for (let r of this._rowElements) r.style.width = `${this.dimensions.css.canvas.width}px`, r.style.height = `${this.dimensions.css.cell.height}px`, r.style.lineHeight = `${this.dimensions.css.cell.height}px`, r.style.overflow = "hidden";
    this._dimensionsStyleElement || (this._dimensionsStyleElement = this._document.createElement("style"), this._screenElement.appendChild(this._dimensionsStyleElement));
    let i = `${this._terminalSelector} .${Le} span { display: inline-block; height: 100%; vertical-align: top;}`;
    this._dimensionsStyleElement.textContent = i, this._selectionContainer.style.height = this._viewportElement.style.height, this._screenElement.style.width = `${this.dimensions.css.canvas.width}px`, this._screenElement.style.height = `${this.dimensions.css.canvas.height}px`;
  }
  _injectCss(e) {
    this._themeStyleElement || (this._themeStyleElement = this._document.createElement("style"), this._screenElement.appendChild(this._themeStyleElement));
    let i = `${this._terminalSelector} .${Le} { pointer-events: none; color: ${e.foreground.css}; font-family: ${this._optionsService.rawOptions.fontFamily}; font-size: ${this._optionsService.rawOptions.fontSize}px; font-kerning: none; white-space: pre}`;
    i += `${this._terminalSelector} .${Le} .xterm-dim { color: ${U.multiplyOpacity(e.foreground, 0.5).css};}`, i += `${this._terminalSelector} span:not(.xterm-bold) { font-weight: ${this._optionsService.rawOptions.fontWeight};}${this._terminalSelector} span.xterm-bold { font-weight: ${this._optionsService.rawOptions.fontWeightBold};}${this._terminalSelector} span.xterm-italic { font-style: italic;}`;
    let r = `blink_underline_${this._terminalClass}`, n = `blink_bar_${this._terminalClass}`, o2 = `blink_block_${this._terminalClass}`;
    i += `@keyframes ${r} { 50% {  border-bottom-style: hidden; }}`, i += `@keyframes ${n} { 50% {  box-shadow: none; }}`, i += `@keyframes ${o2} { 0% {  background-color: ${e.cursor.css};  color: ${e.cursorAccent.css}; } 50% {  background-color: inherit;  color: ${e.cursor.css}; }}`, i += `${this._terminalSelector} .${Le}.${ki} .xterm-cursor.xterm-cursor-blink.xterm-cursor-underline { animation: ${r} 1s step-end infinite;}${this._terminalSelector} .${Le}.${ki} .xterm-cursor.xterm-cursor-blink.xterm-cursor-bar { animation: ${n} 1s step-end infinite;}${this._terminalSelector} .${Le}.${ki} .xterm-cursor.xterm-cursor-blink.xterm-cursor-block { animation: ${o2} 1s step-end infinite;}${this._terminalSelector} .${Le} .xterm-cursor.xterm-cursor-block { background-color: ${e.cursor.css}; color: ${e.cursorAccent.css};}${this._terminalSelector} .${Le} .xterm-cursor.xterm-cursor-block:not(.xterm-cursor-blink) { background-color: ${e.cursor.css} !important; color: ${e.cursorAccent.css} !important;}${this._terminalSelector} .${Le} .xterm-cursor.xterm-cursor-outline { outline: 1px solid ${e.cursor.css}; outline-offset: -1px;}${this._terminalSelector} .${Le} .xterm-cursor.xterm-cursor-bar { box-shadow: ${this._optionsService.rawOptions.cursorWidth}px 0 0 ${e.cursor.css} inset;}${this._terminalSelector} .${Le} .xterm-cursor.xterm-cursor-underline { border-bottom: 1px ${e.cursor.css}; border-bottom-style: solid; height: calc(100% - 1px);}`, i += `${this._terminalSelector} .${Xr} { position: absolute; top: 0; left: 0; z-index: 1; pointer-events: none;}${this._terminalSelector}.focus .${Xr} div { position: absolute; background-color: ${e.selectionBackgroundOpaque.css};}${this._terminalSelector} .${Xr} div { position: absolute; background-color: ${e.selectionInactiveBackgroundOpaque.css};}`;
    for (let [l, a] of e.ansi.entries()) i += `${this._terminalSelector} .${jr}${l} { color: ${a.css}; }${this._terminalSelector} .${jr}${l}.xterm-dim { color: ${U.multiplyOpacity(a, 0.5).css}; }${this._terminalSelector} .${jo}${l} { background-color: ${a.css}; }`;
    i += `${this._terminalSelector} .${jr}${257} { color: ${U.opaque(e.background).css}; }${this._terminalSelector} .${jr}${257}.xterm-dim { color: ${U.multiplyOpacity(U.opaque(e.background), 0.5).css}; }${this._terminalSelector} .${jo}${257} { background-color: ${e.foreground.css}; }`, this._themeStyleElement.textContent = i;
  }
  _setDefaultSpacing() {
    let e = this.dimensions.css.cell.width - this._widthCache.get("W", false, false);
    this._rowContainer.style.letterSpacing = `${e}px`, this._rowFactory.defaultSpacing = e;
  }
  handleDevicePixelRatioChange() {
    this._updateDimensions(), this._widthCache.clear(), this._setDefaultSpacing();
  }
  _refreshRowElements(e, i) {
    for (let r = this._rowElements.length; r <= i; r++) {
      let n = this._document.createElement("div");
      this._rowContainer.appendChild(n), this._rowElements.push(n);
    }
    for (; this._rowElements.length > i; ) this._rowContainer.removeChild(this._rowElements.pop());
  }
  handleResize(e, i) {
    this._refreshRowElements(e, i), this._updateDimensions(), this.handleSelectionChanged(this._selectionRenderModel.selectionStart, this._selectionRenderModel.selectionEnd, this._selectionRenderModel.columnSelectMode);
  }
  handleCharSizeChanged() {
    this._updateDimensions(), this._widthCache.clear(), this._setDefaultSpacing();
  }
  handleBlur() {
    this._rowContainer.classList.remove(ki), this.renderRows(0, this._bufferService.rows - 1);
  }
  handleFocus() {
    this._rowContainer.classList.add(ki), this.renderRows(this._bufferService.buffer.y, this._bufferService.buffer.y);
  }
  handleSelectionChanged(e, i, r) {
    if (this._selectionContainer.replaceChildren(), this._rowFactory.handleSelectionChanged(e, i, r), this.renderRows(0, this._bufferService.rows - 1), !e || !i || (this._selectionRenderModel.update(this._terminal, e, i, r), !this._selectionRenderModel.hasSelection)) return;
    let n = this._selectionRenderModel.viewportStartRow, o2 = this._selectionRenderModel.viewportEndRow, l = this._selectionRenderModel.viewportCappedStartRow, a = this._selectionRenderModel.viewportCappedEndRow, u = this._document.createDocumentFragment();
    if (r) {
      let h2 = e[0] > i[0];
      u.appendChild(this._createSelectionElement(l, h2 ? i[0] : e[0], h2 ? e[0] : i[0], a - l + 1));
    } else {
      let h2 = n === l ? e[0] : 0, c = l === o2 ? i[0] : this._bufferService.cols;
      u.appendChild(this._createSelectionElement(l, h2, c));
      let d = a - l - 1;
      if (u.appendChild(this._createSelectionElement(l + 1, 0, this._bufferService.cols, d)), l !== a) {
        let _2 = o2 === a ? i[0] : this._bufferService.cols;
        u.appendChild(this._createSelectionElement(a, 0, _2));
      }
    }
    this._selectionContainer.appendChild(u);
  }
  _createSelectionElement(e, i, r, n = 1) {
    let o2 = this._document.createElement("div"), l = i * this.dimensions.css.cell.width, a = this.dimensions.css.cell.width * (r - i);
    return l + a > this.dimensions.css.canvas.width && (a = this.dimensions.css.canvas.width - l), o2.style.height = `${n * this.dimensions.css.cell.height}px`, o2.style.top = `${e * this.dimensions.css.cell.height}px`, o2.style.left = `${l}px`, o2.style.width = `${a}px`, o2;
  }
  handleCursorMove() {
  }
  _handleOptionsChanged() {
    this._updateDimensions(), this._injectCss(this._themeService.colors), this._widthCache.setFont(this._optionsService.rawOptions.fontFamily, this._optionsService.rawOptions.fontSize, this._optionsService.rawOptions.fontWeight, this._optionsService.rawOptions.fontWeightBold), this._setDefaultSpacing();
  }
  clear() {
    for (let e of this._rowElements) e.replaceChildren();
  }
  renderRows(e, i) {
    let r = this._bufferService.buffer, n = r.ybase + r.y, o2 = Math.min(r.x, this._bufferService.cols - 1), l = this._coreService.decPrivateModes.cursorBlink ?? this._optionsService.rawOptions.cursorBlink, a = this._coreService.decPrivateModes.cursorStyle ?? this._optionsService.rawOptions.cursorStyle, u = this._optionsService.rawOptions.cursorInactiveStyle;
    for (let h2 = e; h2 <= i; h2++) {
      let c = h2 + r.ydisp, d = this._rowElements[h2], _2 = r.lines.get(c);
      if (!d || !_2) break;
      d.replaceChildren(...this._rowFactory.createRow(_2, c, c === n, a, u, o2, l, this.dimensions.css.cell.width, this._widthCache, -1, -1));
    }
  }
  get _terminalSelector() {
    return `.${_s}${this._terminalClass}`;
  }
  _handleLinkHover(e) {
    this._setCellUnderline(e.x1, e.x2, e.y1, e.y2, e.cols, true);
  }
  _handleLinkLeave(e) {
    this._setCellUnderline(e.x1, e.x2, e.y1, e.y2, e.cols, false);
  }
  _setCellUnderline(e, i, r, n, o2, l) {
    r < 0 && (e = 0), n < 0 && (i = 0);
    let a = this._bufferService.rows - 1;
    r = Math.max(Math.min(r, a), 0), n = Math.max(Math.min(n, a), 0), o2 = Math.min(o2, this._bufferService.cols);
    let u = this._bufferService.buffer, h2 = u.ybase + u.y, c = Math.min(u.x, o2 - 1), d = this._optionsService.rawOptions.cursorBlink, _2 = this._optionsService.rawOptions.cursorStyle, p = this._optionsService.rawOptions.cursorInactiveStyle;
    for (let m = r; m <= n; ++m) {
      let f = m + u.ydisp, A = this._rowElements[m], R = u.lines.get(f);
      if (!A || !R) break;
      A.replaceChildren(...this._rowFactory.createRow(R, f, f === h2, _2, p, c, d, this.dimensions.css.cell.width, this._widthCache, l ? m === r ? e : 0 : -1, l ? (m === n ? i : o2) - 1 : -1));
    }
  }
};
Yt = M([S(7, xt), S(8, nt), S(9, H), S(10, F), S(11, ge), S(12, ae), S(13, Re)], Yt);
var jt = class extends D {
  constructor(e, i, r) {
    super();
    this._optionsService = r;
    this.width = 0;
    this.height = 0;
    this._onCharSizeChange = this._register(new v());
    this.onCharSizeChange = this._onCharSizeChange.event;
    try {
      this._measureStrategy = this._register(new vs(this._optionsService));
    } catch {
      this._measureStrategy = this._register(new bs(e, i, this._optionsService));
    }
    this._register(this._optionsService.onMultipleOptionChange(["fontFamily", "fontSize"], () => this.measure()));
  }
  get hasValidSize() {
    return this.width > 0 && this.height > 0;
  }
  measure() {
    let e = this._measureStrategy.measure();
    (e.width !== this.width || e.height !== this.height) && (this.width = e.width, this.height = e.height, this._onCharSizeChange.fire());
  }
};
jt = M([S(2, H)], jt);
var Zr = class extends D {
  constructor() {
    super(...arguments);
    this._result = { width: 0, height: 0 };
  }
  _validateAndSet(e, i) {
    e !== void 0 && e > 0 && i !== void 0 && i > 0 && (this._result.width = e, this._result.height = i);
  }
};
var bs = class extends Zr {
  constructor(e, i, r) {
    super();
    this._document = e;
    this._parentElement = i;
    this._optionsService = r;
    this._measureElement = this._document.createElement("span"), this._measureElement.classList.add("xterm-char-measure-element"), this._measureElement.textContent = "W".repeat(32), this._measureElement.setAttribute("aria-hidden", "true"), this._measureElement.style.whiteSpace = "pre", this._measureElement.style.fontKerning = "none", this._parentElement.appendChild(this._measureElement);
  }
  measure() {
    return this._measureElement.style.fontFamily = this._optionsService.rawOptions.fontFamily, this._measureElement.style.fontSize = `${this._optionsService.rawOptions.fontSize}px`, this._validateAndSet(Number(this._measureElement.offsetWidth) / 32, Number(this._measureElement.offsetHeight)), this._result;
  }
};
var vs = class extends Zr {
  constructor(e) {
    super();
    this._optionsService = e;
    this._canvas = new OffscreenCanvas(100, 100), this._ctx = this._canvas.getContext("2d");
    let i = this._ctx.measureText("W");
    if (!("width" in i && "fontBoundingBoxAscent" in i && "fontBoundingBoxDescent" in i)) throw new Error("Required font metrics not supported");
  }
  measure() {
    this._ctx.font = `${this._optionsService.rawOptions.fontSize}px ${this._optionsService.rawOptions.fontFamily}`;
    let e = this._ctx.measureText("W");
    return this._validateAndSet(e.width, e.fontBoundingBoxAscent + e.fontBoundingBoxDescent), this._result;
  }
};
var Jr = class extends D {
  constructor(e, i, r) {
    super();
    this._textarea = e;
    this._window = i;
    this.mainDocument = r;
    this._isFocused = false;
    this._cachedIsFocused = void 0;
    this._screenDprMonitor = this._register(new gs(this._window));
    this._onDprChange = this._register(new v());
    this.onDprChange = this._onDprChange.event;
    this._onWindowChange = this._register(new v());
    this.onWindowChange = this._onWindowChange.event;
    this._register(this.onWindowChange((n) => this._screenDprMonitor.setWindow(n))), this._register($.forward(this._screenDprMonitor.onDprChange, this._onDprChange)), this._register(L(this._textarea, "focus", () => this._isFocused = true)), this._register(L(this._textarea, "blur", () => this._isFocused = false));
  }
  get window() {
    return this._window;
  }
  set window(e) {
    this._window !== e && (this._window = e, this._onWindowChange.fire(this._window));
  }
  get dpr() {
    return this.window.devicePixelRatio;
  }
  get isFocused() {
    return this._cachedIsFocused === void 0 && (this._cachedIsFocused = this._isFocused && this._textarea.ownerDocument.hasFocus(), queueMicrotask(() => this._cachedIsFocused = void 0)), this._cachedIsFocused;
  }
};
var gs = class extends D {
  constructor(e) {
    super();
    this._parentWindow = e;
    this._windowResizeListener = this._register(new ye());
    this._onDprChange = this._register(new v());
    this.onDprChange = this._onDprChange.event;
    this._outerListener = () => this._setDprAndFireIfDiffers(), this._currentDevicePixelRatio = this._parentWindow.devicePixelRatio, this._updateDpr(), this._setWindowResizeListener(), this._register(C(() => this.clearListener()));
  }
  setWindow(e) {
    this._parentWindow = e, this._setWindowResizeListener(), this._setDprAndFireIfDiffers();
  }
  _setWindowResizeListener() {
    this._windowResizeListener.value = L(this._parentWindow, "resize", () => this._setDprAndFireIfDiffers());
  }
  _setDprAndFireIfDiffers() {
    this._parentWindow.devicePixelRatio !== this._currentDevicePixelRatio && this._onDprChange.fire(this._parentWindow.devicePixelRatio), this._updateDpr();
  }
  _updateDpr() {
    this._outerListener && (this._resolutionMediaMatchList?.removeListener(this._outerListener), this._currentDevicePixelRatio = this._parentWindow.devicePixelRatio, this._resolutionMediaMatchList = this._parentWindow.matchMedia(`screen and (resolution: ${this._parentWindow.devicePixelRatio}dppx)`), this._resolutionMediaMatchList.addListener(this._outerListener));
  }
  clearListener() {
    !this._resolutionMediaMatchList || !this._outerListener || (this._resolutionMediaMatchList.removeListener(this._outerListener), this._resolutionMediaMatchList = void 0, this._outerListener = void 0);
  }
};
var Qr = class extends D {
  constructor() {
    super();
    this.linkProviders = [];
    this._register(C(() => this.linkProviders.length = 0));
  }
  registerLinkProvider(e) {
    return this.linkProviders.push(e), { dispose: () => {
      let i = this.linkProviders.indexOf(e);
      i !== -1 && this.linkProviders.splice(i, 1);
    } };
  }
};
function Ci(s15, t, e) {
  let i = e.getBoundingClientRect(), r = s15.getComputedStyle(e), n = parseInt(r.getPropertyValue("padding-left")), o2 = parseInt(r.getPropertyValue("padding-top"));
  return [t.clientX - i.left - n, t.clientY - i.top - o2];
}
function Xo(s15, t, e, i, r, n, o2, l, a) {
  if (!n) return;
  let u = Ci(s15, t, e);
  if (u) return u[0] = Math.ceil((u[0] + (a ? o2 / 2 : 0)) / o2), u[1] = Math.ceil(u[1] / l), u[0] = Math.min(Math.max(u[0], 1), i + (a ? 1 : 0)), u[1] = Math.min(Math.max(u[1], 1), r), u;
}
var Xt = class {
  constructor(t, e) {
    this._renderService = t;
    this._charSizeService = e;
  }
  getCoords(t, e, i, r, n) {
    return Xo(window, t, e, i, r, this._charSizeService.hasValidSize, this._renderService.dimensions.css.cell.width, this._renderService.dimensions.css.cell.height, n);
  }
  getMouseReportCoords(t, e) {
    let i = Ci(window, t, e);
    if (this._charSizeService.hasValidSize) return i[0] = Math.min(Math.max(i[0], 0), this._renderService.dimensions.css.canvas.width - 1), i[1] = Math.min(Math.max(i[1], 0), this._renderService.dimensions.css.canvas.height - 1), { col: Math.floor(i[0] / this._renderService.dimensions.css.cell.width), row: Math.floor(i[1] / this._renderService.dimensions.css.cell.height), x: Math.floor(i[0]), y: Math.floor(i[1]) };
  }
};
Xt = M([S(0, ce), S(1, nt)], Xt);
var en = class {
  constructor(t, e) {
    this._renderCallback = t;
    this._coreBrowserService = e;
    this._refreshCallbacks = [];
  }
  dispose() {
    this._animationFrame && (this._coreBrowserService.window.cancelAnimationFrame(this._animationFrame), this._animationFrame = void 0);
  }
  addRefreshCallback(t) {
    return this._refreshCallbacks.push(t), this._animationFrame || (this._animationFrame = this._coreBrowserService.window.requestAnimationFrame(() => this._innerRefresh())), this._animationFrame;
  }
  refresh(t, e, i) {
    this._rowCount = i, t = t !== void 0 ? t : 0, e = e !== void 0 ? e : this._rowCount - 1, this._rowStart = this._rowStart !== void 0 ? Math.min(this._rowStart, t) : t, this._rowEnd = this._rowEnd !== void 0 ? Math.max(this._rowEnd, e) : e, !this._animationFrame && (this._animationFrame = this._coreBrowserService.window.requestAnimationFrame(() => this._innerRefresh()));
  }
  _innerRefresh() {
    if (this._animationFrame = void 0, this._rowStart === void 0 || this._rowEnd === void 0 || this._rowCount === void 0) {
      this._runRefreshCallbacks();
      return;
    }
    let t = Math.max(this._rowStart, 0), e = Math.min(this._rowEnd, this._rowCount - 1);
    this._rowStart = void 0, this._rowEnd = void 0, this._renderCallback(t, e), this._runRefreshCallbacks();
  }
  _runRefreshCallbacks() {
    for (let t of this._refreshCallbacks) t(0);
    this._refreshCallbacks = [];
  }
};
var tn = {};
Ll(tn, { getSafariVersion: () => Ha, isChromeOS: () => Ts, isFirefox: () => Ss, isIpad: () => Wa, isIphone: () => Ua, isLegacyEdge: () => Fa, isLinux: () => Bi, isMac: () => Zt, isNode: () => Mi, isSafari: () => Zo, isWindows: () => Es });
var Mi = typeof process < "u" && "title" in process;
var Pi = Mi ? "node" : navigator.userAgent;
var Oi = Mi ? "node" : navigator.platform;
var Ss = Pi.includes("Firefox");
var Fa = Pi.includes("Edge");
var Zo = /^((?!chrome|android).)*safari/i.test(Pi);
function Ha() {
  if (!Zo) return 0;
  let s15 = Pi.match(/Version\/(\d+)/);
  return s15 === null || s15.length < 2 ? 0 : parseInt(s15[1]);
}
var Zt = ["Macintosh", "MacIntel", "MacPPC", "Mac68K"].includes(Oi);
var Wa = Oi === "iPad";
var Ua = Oi === "iPhone";
var Es = ["Windows", "Win16", "Win32", "WinCE"].includes(Oi);
var Bi = Oi.indexOf("Linux") >= 0;
var Ts = /\bCrOS\b/.test(Pi);
var rn = class {
  constructor() {
    this._tasks = [];
    this._i = 0;
  }
  enqueue(t) {
    this._tasks.push(t), this._start();
  }
  flush() {
    for (; this._i < this._tasks.length; ) this._tasks[this._i]() || this._i++;
    this.clear();
  }
  clear() {
    this._idleCallback && (this._cancelCallback(this._idleCallback), this._idleCallback = void 0), this._i = 0, this._tasks.length = 0;
  }
  _start() {
    this._idleCallback || (this._idleCallback = this._requestCallback(this._process.bind(this)));
  }
  _process(t) {
    this._idleCallback = void 0;
    let e = 0, i = 0, r = t.timeRemaining(), n = 0;
    for (; this._i < this._tasks.length; ) {
      if (e = performance.now(), this._tasks[this._i]() || this._i++, e = Math.max(1, performance.now() - e), i = Math.max(e, i), n = t.timeRemaining(), i * 1.5 > n) {
        r - e < -20 && console.warn(`task queue exceeded allotted deadline by ${Math.abs(Math.round(r - e))}ms`), this._start();
        return;
      }
      r = n;
    }
    this.clear();
  }
};
var Is = class extends rn {
  _requestCallback(t) {
    return setTimeout(() => t(this._createDeadline(16)));
  }
  _cancelCallback(t) {
    clearTimeout(t);
  }
  _createDeadline(t) {
    let e = performance.now() + t;
    return { timeRemaining: () => Math.max(0, e - performance.now()) };
  }
};
var ys = class extends rn {
  _requestCallback(t) {
    return requestIdleCallback(t);
  }
  _cancelCallback(t) {
    cancelIdleCallback(t);
  }
};
var Jt = !Mi && "requestIdleCallback" in window ? ys : Is;
var nn = class {
  constructor() {
    this._queue = new Jt();
  }
  set(t) {
    this._queue.clear(), this._queue.enqueue(t);
  }
  flush() {
    this._queue.flush();
  }
};
var Qt = class extends D {
  constructor(e, i, r, n, o2, l, a, u, h2) {
    super();
    this._rowCount = e;
    this._optionsService = r;
    this._charSizeService = n;
    this._coreService = o2;
    this._coreBrowserService = u;
    this._renderer = this._register(new ye());
    this._pausedResizeTask = new nn();
    this._observerDisposable = this._register(new ye());
    this._isPaused = false;
    this._needsFullRefresh = false;
    this._isNextRenderRedrawOnly = true;
    this._needsSelectionRefresh = false;
    this._canvasWidth = 0;
    this._canvasHeight = 0;
    this._selectionState = { start: void 0, end: void 0, columnSelectMode: false };
    this._onDimensionsChange = this._register(new v());
    this.onDimensionsChange = this._onDimensionsChange.event;
    this._onRenderedViewportChange = this._register(new v());
    this.onRenderedViewportChange = this._onRenderedViewportChange.event;
    this._onRender = this._register(new v());
    this.onRender = this._onRender.event;
    this._onRefreshRequest = this._register(new v());
    this.onRefreshRequest = this._onRefreshRequest.event;
    this._renderDebouncer = new en((c, d) => this._renderRows(c, d), this._coreBrowserService), this._register(this._renderDebouncer), this._syncOutputHandler = new xs(this._coreBrowserService, this._coreService, () => this._fullRefresh()), this._register(C(() => this._syncOutputHandler.dispose())), this._register(this._coreBrowserService.onDprChange(() => this.handleDevicePixelRatioChange())), this._register(a.onResize(() => this._fullRefresh())), this._register(a.buffers.onBufferActivate(() => this._renderer.value?.clear())), this._register(this._optionsService.onOptionChange(() => this._handleOptionsChanged())), this._register(this._charSizeService.onCharSizeChange(() => this.handleCharSizeChanged())), this._register(l.onDecorationRegistered(() => this._fullRefresh())), this._register(l.onDecorationRemoved(() => this._fullRefresh())), this._register(this._optionsService.onMultipleOptionChange(["customGlyphs", "drawBoldTextInBrightColors", "letterSpacing", "lineHeight", "fontFamily", "fontSize", "fontWeight", "fontWeightBold", "minimumContrastRatio", "rescaleOverlappingGlyphs"], () => {
      this.clear(), this.handleResize(a.cols, a.rows), this._fullRefresh();
    })), this._register(this._optionsService.onMultipleOptionChange(["cursorBlink", "cursorStyle"], () => this.refreshRows(a.buffer.y, a.buffer.y, true))), this._register(h2.onChangeColors(() => this._fullRefresh())), this._registerIntersectionObserver(this._coreBrowserService.window, i), this._register(this._coreBrowserService.onWindowChange((c) => this._registerIntersectionObserver(c, i)));
  }
  get dimensions() {
    return this._renderer.value.dimensions;
  }
  _registerIntersectionObserver(e, i) {
    if ("IntersectionObserver" in e) {
      let r = new e.IntersectionObserver((n) => this._handleIntersectionChange(n[n.length - 1]), { threshold: 0 });
      r.observe(i), this._observerDisposable.value = C(() => r.disconnect());
    }
  }
  _handleIntersectionChange(e) {
    this._isPaused = e.isIntersecting === void 0 ? e.intersectionRatio === 0 : !e.isIntersecting, !this._isPaused && !this._charSizeService.hasValidSize && this._charSizeService.measure(), !this._isPaused && this._needsFullRefresh && (this._pausedResizeTask.flush(), this.refreshRows(0, this._rowCount - 1), this._needsFullRefresh = false);
  }
  refreshRows(e, i, r = false) {
    if (this._isPaused) {
      this._needsFullRefresh = true;
      return;
    }
    if (this._coreService.decPrivateModes.synchronizedOutput) {
      this._syncOutputHandler.bufferRows(e, i);
      return;
    }
    let n = this._syncOutputHandler.flush();
    n && (e = Math.min(e, n.start), i = Math.max(i, n.end)), r || (this._isNextRenderRedrawOnly = false), this._renderDebouncer.refresh(e, i, this._rowCount);
  }
  _renderRows(e, i) {
    if (this._renderer.value) {
      if (this._coreService.decPrivateModes.synchronizedOutput) {
        this._syncOutputHandler.bufferRows(e, i);
        return;
      }
      e = Math.min(e, this._rowCount - 1), i = Math.min(i, this._rowCount - 1), this._renderer.value.renderRows(e, i), this._needsSelectionRefresh && (this._renderer.value.handleSelectionChanged(this._selectionState.start, this._selectionState.end, this._selectionState.columnSelectMode), this._needsSelectionRefresh = false), this._isNextRenderRedrawOnly || this._onRenderedViewportChange.fire({ start: e, end: i }), this._onRender.fire({ start: e, end: i }), this._isNextRenderRedrawOnly = true;
    }
  }
  resize(e, i) {
    this._rowCount = i, this._fireOnCanvasResize();
  }
  _handleOptionsChanged() {
    this._renderer.value && (this.refreshRows(0, this._rowCount - 1), this._fireOnCanvasResize());
  }
  _fireOnCanvasResize() {
    this._renderer.value && (this._renderer.value.dimensions.css.canvas.width === this._canvasWidth && this._renderer.value.dimensions.css.canvas.height === this._canvasHeight || this._onDimensionsChange.fire(this._renderer.value.dimensions));
  }
  hasRenderer() {
    return !!this._renderer.value;
  }
  setRenderer(e) {
    this._renderer.value = e, this._renderer.value && (this._renderer.value.onRequestRedraw((i) => this.refreshRows(i.start, i.end, true)), this._needsSelectionRefresh = true, this._fullRefresh());
  }
  addRefreshCallback(e) {
    return this._renderDebouncer.addRefreshCallback(e);
  }
  _fullRefresh() {
    this._isPaused ? this._needsFullRefresh = true : this.refreshRows(0, this._rowCount - 1);
  }
  clearTextureAtlas() {
    this._renderer.value && (this._renderer.value.clearTextureAtlas?.(), this._fullRefresh());
  }
  handleDevicePixelRatioChange() {
    this._charSizeService.measure(), this._renderer.value && (this._renderer.value.handleDevicePixelRatioChange(), this.refreshRows(0, this._rowCount - 1));
  }
  handleResize(e, i) {
    this._renderer.value && (this._isPaused ? this._pausedResizeTask.set(() => this._renderer.value?.handleResize(e, i)) : this._renderer.value.handleResize(e, i), this._fullRefresh());
  }
  handleCharSizeChanged() {
    this._renderer.value?.handleCharSizeChanged();
  }
  handleBlur() {
    this._renderer.value?.handleBlur();
  }
  handleFocus() {
    this._renderer.value?.handleFocus();
  }
  handleSelectionChanged(e, i, r) {
    this._selectionState.start = e, this._selectionState.end = i, this._selectionState.columnSelectMode = r, this._renderer.value?.handleSelectionChanged(e, i, r);
  }
  handleCursorMove() {
    this._renderer.value?.handleCursorMove();
  }
  clear() {
    this._renderer.value?.clear();
  }
};
Qt = M([S(2, H), S(3, nt), S(4, ge), S(5, Be), S(6, F), S(7, ae), S(8, Re)], Qt);
var xs = class {
  constructor(t, e, i) {
    this._coreBrowserService = t;
    this._coreService = e;
    this._onTimeout = i;
    this._start = 0;
    this._end = 0;
    this._isBuffering = false;
  }
  bufferRows(t, e) {
    this._isBuffering ? (this._start = Math.min(this._start, t), this._end = Math.max(this._end, e)) : (this._start = t, this._end = e, this._isBuffering = true), this._timeout === void 0 && (this._timeout = this._coreBrowserService.window.setTimeout(() => {
      this._timeout = void 0, this._coreService.decPrivateModes.synchronizedOutput = false, this._onTimeout();
    }, 1e3));
  }
  flush() {
    if (this._timeout !== void 0 && (this._coreBrowserService.window.clearTimeout(this._timeout), this._timeout = void 0), !this._isBuffering) return;
    let t = { start: this._start, end: this._end };
    return this._isBuffering = false, t;
  }
  dispose() {
    this._timeout !== void 0 && (this._coreBrowserService.window.clearTimeout(this._timeout), this._timeout = void 0);
  }
};
function Jo(s15, t, e, i) {
  let r = e.buffer.x, n = e.buffer.y;
  if (!e.buffer.hasScrollback) return Ga(r, n, s15, t, e, i) + sn(n, t, e, i) + $a(r, n, s15, t, e, i);
  let o2;
  if (n === t) return o2 = r > s15 ? "D" : "C", Fi(Math.abs(r - s15), Ni(o2, i));
  o2 = n > t ? "D" : "C";
  let l = Math.abs(n - t), a = za(n > t ? s15 : r, e) + (l - 1) * e.cols + 1 + Ka(n > t ? r : s15, e);
  return Fi(a, Ni(o2, i));
}
function Ka(s15, t) {
  return s15 - 1;
}
function za(s15, t) {
  return t.cols - s15;
}
function Ga(s15, t, e, i, r, n) {
  return sn(t, i, r, n).length === 0 ? "" : Fi(el(s15, t, s15, t - gt(t, r), false, r).length, Ni("D", n));
}
function sn(s15, t, e, i) {
  let r = s15 - gt(s15, e), n = t - gt(t, e), o2 = Math.abs(r - n) - Va(s15, t, e);
  return Fi(o2, Ni(Qo(s15, t), i));
}
function $a(s15, t, e, i, r, n) {
  let o2;
  sn(t, i, r, n).length > 0 ? o2 = i - gt(i, r) : o2 = t;
  let l = i, a = qa(s15, t, e, i, r, n);
  return Fi(el(s15, o2, e, l, a === "C", r).length, Ni(a, n));
}
function Va(s15, t, e) {
  let i = 0, r = s15 - gt(s15, e), n = t - gt(t, e);
  for (let o2 = 0; o2 < Math.abs(r - n); o2++) {
    let l = Qo(s15, t) === "A" ? -1 : 1;
    e.buffer.lines.get(r + l * o2)?.isWrapped && i++;
  }
  return i;
}
function gt(s15, t) {
  let e = 0, i = t.buffer.lines.get(s15), r = i?.isWrapped;
  for (; r && s15 >= 0 && s15 < t.rows; ) e++, i = t.buffer.lines.get(--s15), r = i?.isWrapped;
  return e;
}
function qa(s15, t, e, i, r, n) {
  let o2;
  return sn(e, i, r, n).length > 0 ? o2 = i - gt(i, r) : o2 = t, s15 < e && o2 <= i || s15 >= e && o2 < i ? "C" : "D";
}
function Qo(s15, t) {
  return s15 > t ? "A" : "B";
}
function el(s15, t, e, i, r, n) {
  let o2 = s15, l = t, a = "";
  for (; (o2 !== e || l !== i) && l >= 0 && l < n.buffer.lines.length; ) o2 += r ? 1 : -1, r && o2 > n.cols - 1 ? (a += n.buffer.translateBufferLineToString(l, false, s15, o2), o2 = 0, s15 = 0, l++) : !r && o2 < 0 && (a += n.buffer.translateBufferLineToString(l, false, 0, s15 + 1), o2 = n.cols - 1, s15 = o2, l--);
  return a + n.buffer.translateBufferLineToString(l, false, s15, o2);
}
function Ni(s15, t) {
  let e = t ? "O" : "[";
  return b.ESC + e + s15;
}
function Fi(s15, t) {
  s15 = Math.floor(s15);
  let e = "";
  for (let i = 0; i < s15; i++) e += t;
  return e;
}
var on = class {
  constructor(t) {
    this._bufferService = t;
    this.isSelectAllActive = false;
    this.selectionStartLength = 0;
  }
  clearSelection() {
    this.selectionStart = void 0, this.selectionEnd = void 0, this.isSelectAllActive = false, this.selectionStartLength = 0;
  }
  get finalSelectionStart() {
    return this.isSelectAllActive ? [0, 0] : !this.selectionEnd || !this.selectionStart ? this.selectionStart : this.areSelectionValuesReversed() ? this.selectionEnd : this.selectionStart;
  }
  get finalSelectionEnd() {
    if (this.isSelectAllActive) return [this._bufferService.cols, this._bufferService.buffer.ybase + this._bufferService.rows - 1];
    if (this.selectionStart) {
      if (!this.selectionEnd || this.areSelectionValuesReversed()) {
        let t = this.selectionStart[0] + this.selectionStartLength;
        return t > this._bufferService.cols ? t % this._bufferService.cols === 0 ? [this._bufferService.cols, this.selectionStart[1] + Math.floor(t / this._bufferService.cols) - 1] : [t % this._bufferService.cols, this.selectionStart[1] + Math.floor(t / this._bufferService.cols)] : [t, this.selectionStart[1]];
      }
      if (this.selectionStartLength && this.selectionEnd[1] === this.selectionStart[1]) {
        let t = this.selectionStart[0] + this.selectionStartLength;
        return t > this._bufferService.cols ? [t % this._bufferService.cols, this.selectionStart[1] + Math.floor(t / this._bufferService.cols)] : [Math.max(t, this.selectionEnd[0]), this.selectionEnd[1]];
      }
      return this.selectionEnd;
    }
  }
  areSelectionValuesReversed() {
    let t = this.selectionStart, e = this.selectionEnd;
    return !t || !e ? false : t[1] > e[1] || t[1] === e[1] && t[0] > e[0];
  }
  handleTrim(t) {
    return this.selectionStart && (this.selectionStart[1] -= t), this.selectionEnd && (this.selectionEnd[1] -= t), this.selectionEnd && this.selectionEnd[1] < 0 ? (this.clearSelection(), true) : (this.selectionStart && this.selectionStart[1] < 0 && (this.selectionStart[1] = 0), false);
  }
};
function ws(s15, t) {
  if (s15.start.y > s15.end.y) throw new Error(`Buffer range end (${s15.end.x}, ${s15.end.y}) cannot be before start (${s15.start.x}, ${s15.start.y})`);
  return t * (s15.end.y - s15.start.y) + (s15.end.x - s15.start.x + 1);
}
var Ds = 50;
var Ya = 15;
var ja = 50;
var Xa = 500;
var Za = "\xA0";
var Ja = new RegExp(Za, "g");
var ei = class extends D {
  constructor(e, i, r, n, o2, l, a, u, h2) {
    super();
    this._element = e;
    this._screenElement = i;
    this._linkifier = r;
    this._bufferService = n;
    this._coreService = o2;
    this._mouseService = l;
    this._optionsService = a;
    this._renderService = u;
    this._coreBrowserService = h2;
    this._dragScrollAmount = 0;
    this._enabled = true;
    this._workCell = new q();
    this._mouseDownTimeStamp = 0;
    this._oldHasSelection = false;
    this._oldSelectionStart = void 0;
    this._oldSelectionEnd = void 0;
    this._onLinuxMouseSelection = this._register(new v());
    this.onLinuxMouseSelection = this._onLinuxMouseSelection.event;
    this._onRedrawRequest = this._register(new v());
    this.onRequestRedraw = this._onRedrawRequest.event;
    this._onSelectionChange = this._register(new v());
    this.onSelectionChange = this._onSelectionChange.event;
    this._onRequestScrollLines = this._register(new v());
    this.onRequestScrollLines = this._onRequestScrollLines.event;
    this._mouseMoveListener = (c) => this._handleMouseMove(c), this._mouseUpListener = (c) => this._handleMouseUp(c), this._coreService.onUserInput(() => {
      this.hasSelection && this.clearSelection();
    }), this._trimListener = this._bufferService.buffer.lines.onTrim((c) => this._handleTrim(c)), this._register(this._bufferService.buffers.onBufferActivate((c) => this._handleBufferActivate(c))), this.enable(), this._model = new on(this._bufferService), this._activeSelectionMode = 0, this._register(C(() => {
      this._removeMouseDownListeners();
    })), this._register(this._bufferService.onResize((c) => {
      c.rowsChanged && this.clearSelection();
    }));
  }
  reset() {
    this.clearSelection();
  }
  disable() {
    this.clearSelection(), this._enabled = false;
  }
  enable() {
    this._enabled = true;
  }
  get selectionStart() {
    return this._model.finalSelectionStart;
  }
  get selectionEnd() {
    return this._model.finalSelectionEnd;
  }
  get hasSelection() {
    let e = this._model.finalSelectionStart, i = this._model.finalSelectionEnd;
    return !e || !i ? false : e[0] !== i[0] || e[1] !== i[1];
  }
  get selectionText() {
    let e = this._model.finalSelectionStart, i = this._model.finalSelectionEnd;
    if (!e || !i) return "";
    let r = this._bufferService.buffer, n = [];
    if (this._activeSelectionMode === 3) {
      if (e[0] === i[0]) return "";
      let l = e[0] < i[0] ? e[0] : i[0], a = e[0] < i[0] ? i[0] : e[0];
      for (let u = e[1]; u <= i[1]; u++) {
        let h2 = r.translateBufferLineToString(u, true, l, a);
        n.push(h2);
      }
    } else {
      let l = e[1] === i[1] ? i[0] : void 0;
      n.push(r.translateBufferLineToString(e[1], true, e[0], l));
      for (let a = e[1] + 1; a <= i[1] - 1; a++) {
        let u = r.lines.get(a), h2 = r.translateBufferLineToString(a, true);
        u?.isWrapped ? n[n.length - 1] += h2 : n.push(h2);
      }
      if (e[1] !== i[1]) {
        let a = r.lines.get(i[1]), u = r.translateBufferLineToString(i[1], true, 0, i[0]);
        a && a.isWrapped ? n[n.length - 1] += u : n.push(u);
      }
    }
    return n.map((l) => l.replace(Ja, " ")).join(Es ? `\r
` : `
`);
  }
  clearSelection() {
    this._model.clearSelection(), this._removeMouseDownListeners(), this.refresh(), this._onSelectionChange.fire();
  }
  refresh(e) {
    this._refreshAnimationFrame || (this._refreshAnimationFrame = this._coreBrowserService.window.requestAnimationFrame(() => this._refresh())), Bi && e && this.selectionText.length && this._onLinuxMouseSelection.fire(this.selectionText);
  }
  _refresh() {
    this._refreshAnimationFrame = void 0, this._onRedrawRequest.fire({ start: this._model.finalSelectionStart, end: this._model.finalSelectionEnd, columnSelectMode: this._activeSelectionMode === 3 });
  }
  _isClickInSelection(e) {
    let i = this._getMouseBufferCoords(e), r = this._model.finalSelectionStart, n = this._model.finalSelectionEnd;
    return !r || !n || !i ? false : this._areCoordsInSelection(i, r, n);
  }
  isCellInSelection(e, i) {
    let r = this._model.finalSelectionStart, n = this._model.finalSelectionEnd;
    return !r || !n ? false : this._areCoordsInSelection([e, i], r, n);
  }
  _areCoordsInSelection(e, i, r) {
    return e[1] > i[1] && e[1] < r[1] || i[1] === r[1] && e[1] === i[1] && e[0] >= i[0] && e[0] < r[0] || i[1] < r[1] && e[1] === r[1] && e[0] < r[0] || i[1] < r[1] && e[1] === i[1] && e[0] >= i[0];
  }
  _selectWordAtCursor(e, i) {
    let r = this._linkifier.currentLink?.link?.range;
    if (r) return this._model.selectionStart = [r.start.x - 1, r.start.y - 1], this._model.selectionStartLength = ws(r, this._bufferService.cols), this._model.selectionEnd = void 0, true;
    let n = this._getMouseBufferCoords(e);
    return n ? (this._selectWordAt(n, i), this._model.selectionEnd = void 0, true) : false;
  }
  selectAll() {
    this._model.isSelectAllActive = true, this.refresh(), this._onSelectionChange.fire();
  }
  selectLines(e, i) {
    this._model.clearSelection(), e = Math.max(e, 0), i = Math.min(i, this._bufferService.buffer.lines.length - 1), this._model.selectionStart = [0, e], this._model.selectionEnd = [this._bufferService.cols, i], this.refresh(), this._onSelectionChange.fire();
  }
  _handleTrim(e) {
    this._model.handleTrim(e) && this.refresh();
  }
  _getMouseBufferCoords(e) {
    let i = this._mouseService.getCoords(e, this._screenElement, this._bufferService.cols, this._bufferService.rows, true);
    if (i) return i[0]--, i[1]--, i[1] += this._bufferService.buffer.ydisp, i;
  }
  _getMouseEventScrollAmount(e) {
    let i = Ci(this._coreBrowserService.window, e, this._screenElement)[1], r = this._renderService.dimensions.css.canvas.height;
    return i >= 0 && i <= r ? 0 : (i > r && (i -= r), i = Math.min(Math.max(i, -Ds), Ds), i /= Ds, i / Math.abs(i) + Math.round(i * (Ya - 1)));
  }
  shouldForceSelection(e) {
    return Zt ? e.altKey && this._optionsService.rawOptions.macOptionClickForcesSelection : e.shiftKey;
  }
  handleMouseDown(e) {
    if (this._mouseDownTimeStamp = e.timeStamp, !(e.button === 2 && this.hasSelection) && e.button === 0) {
      if (!this._enabled) {
        if (!this.shouldForceSelection(e)) return;
        e.stopPropagation();
      }
      e.preventDefault(), this._dragScrollAmount = 0, this._enabled && e.shiftKey ? this._handleIncrementalClick(e) : e.detail === 1 ? this._handleSingleClick(e) : e.detail === 2 ? this._handleDoubleClick(e) : e.detail === 3 && this._handleTripleClick(e), this._addMouseDownListeners(), this.refresh(true);
    }
  }
  _addMouseDownListeners() {
    this._screenElement.ownerDocument && (this._screenElement.ownerDocument.addEventListener("mousemove", this._mouseMoveListener), this._screenElement.ownerDocument.addEventListener("mouseup", this._mouseUpListener)), this._dragScrollIntervalTimer = this._coreBrowserService.window.setInterval(() => this._dragScroll(), ja);
  }
  _removeMouseDownListeners() {
    this._screenElement.ownerDocument && (this._screenElement.ownerDocument.removeEventListener("mousemove", this._mouseMoveListener), this._screenElement.ownerDocument.removeEventListener("mouseup", this._mouseUpListener)), this._coreBrowserService.window.clearInterval(this._dragScrollIntervalTimer), this._dragScrollIntervalTimer = void 0;
  }
  _handleIncrementalClick(e) {
    this._model.selectionStart && (this._model.selectionEnd = this._getMouseBufferCoords(e));
  }
  _handleSingleClick(e) {
    if (this._model.selectionStartLength = 0, this._model.isSelectAllActive = false, this._activeSelectionMode = this.shouldColumnSelect(e) ? 3 : 0, this._model.selectionStart = this._getMouseBufferCoords(e), !this._model.selectionStart) return;
    this._model.selectionEnd = void 0;
    let i = this._bufferService.buffer.lines.get(this._model.selectionStart[1]);
    i && i.length !== this._model.selectionStart[0] && i.hasWidth(this._model.selectionStart[0]) === 0 && this._model.selectionStart[0]++;
  }
  _handleDoubleClick(e) {
    this._selectWordAtCursor(e, true) && (this._activeSelectionMode = 1);
  }
  _handleTripleClick(e) {
    let i = this._getMouseBufferCoords(e);
    i && (this._activeSelectionMode = 2, this._selectLineAt(i[1]));
  }
  shouldColumnSelect(e) {
    return e.altKey && !(Zt && this._optionsService.rawOptions.macOptionClickForcesSelection);
  }
  _handleMouseMove(e) {
    if (e.stopImmediatePropagation(), !this._model.selectionStart) return;
    let i = this._model.selectionEnd ? [this._model.selectionEnd[0], this._model.selectionEnd[1]] : null;
    if (this._model.selectionEnd = this._getMouseBufferCoords(e), !this._model.selectionEnd) {
      this.refresh(true);
      return;
    }
    this._activeSelectionMode === 2 ? this._model.selectionEnd[1] < this._model.selectionStart[1] ? this._model.selectionEnd[0] = 0 : this._model.selectionEnd[0] = this._bufferService.cols : this._activeSelectionMode === 1 && this._selectToWordAt(this._model.selectionEnd), this._dragScrollAmount = this._getMouseEventScrollAmount(e), this._activeSelectionMode !== 3 && (this._dragScrollAmount > 0 ? this._model.selectionEnd[0] = this._bufferService.cols : this._dragScrollAmount < 0 && (this._model.selectionEnd[0] = 0));
    let r = this._bufferService.buffer;
    if (this._model.selectionEnd[1] < r.lines.length) {
      let n = r.lines.get(this._model.selectionEnd[1]);
      n && n.hasWidth(this._model.selectionEnd[0]) === 0 && this._model.selectionEnd[0] < this._bufferService.cols && this._model.selectionEnd[0]++;
    }
    (!i || i[0] !== this._model.selectionEnd[0] || i[1] !== this._model.selectionEnd[1]) && this.refresh(true);
  }
  _dragScroll() {
    if (!(!this._model.selectionEnd || !this._model.selectionStart) && this._dragScrollAmount) {
      this._onRequestScrollLines.fire({ amount: this._dragScrollAmount, suppressScrollEvent: false });
      let e = this._bufferService.buffer;
      this._dragScrollAmount > 0 ? (this._activeSelectionMode !== 3 && (this._model.selectionEnd[0] = this._bufferService.cols), this._model.selectionEnd[1] = Math.min(e.ydisp + this._bufferService.rows, e.lines.length - 1)) : (this._activeSelectionMode !== 3 && (this._model.selectionEnd[0] = 0), this._model.selectionEnd[1] = e.ydisp), this.refresh();
    }
  }
  _handleMouseUp(e) {
    let i = e.timeStamp - this._mouseDownTimeStamp;
    if (this._removeMouseDownListeners(), this.selectionText.length <= 1 && i < Xa && e.altKey && this._optionsService.rawOptions.altClickMovesCursor) {
      if (this._bufferService.buffer.ybase === this._bufferService.buffer.ydisp) {
        let r = this._mouseService.getCoords(e, this._element, this._bufferService.cols, this._bufferService.rows, false);
        if (r && r[0] !== void 0 && r[1] !== void 0) {
          let n = Jo(r[0] - 1, r[1] - 1, this._bufferService, this._coreService.decPrivateModes.applicationCursorKeys);
          this._coreService.triggerDataEvent(n, true);
        }
      }
    } else this._fireEventIfSelectionChanged();
  }
  _fireEventIfSelectionChanged() {
    let e = this._model.finalSelectionStart, i = this._model.finalSelectionEnd, r = !!e && !!i && (e[0] !== i[0] || e[1] !== i[1]);
    if (!r) {
      this._oldHasSelection && this._fireOnSelectionChange(e, i, r);
      return;
    }
    !e || !i || (!this._oldSelectionStart || !this._oldSelectionEnd || e[0] !== this._oldSelectionStart[0] || e[1] !== this._oldSelectionStart[1] || i[0] !== this._oldSelectionEnd[0] || i[1] !== this._oldSelectionEnd[1]) && this._fireOnSelectionChange(e, i, r);
  }
  _fireOnSelectionChange(e, i, r) {
    this._oldSelectionStart = e, this._oldSelectionEnd = i, this._oldHasSelection = r, this._onSelectionChange.fire();
  }
  _handleBufferActivate(e) {
    this.clearSelection(), this._trimListener.dispose(), this._trimListener = e.activeBuffer.lines.onTrim((i) => this._handleTrim(i));
  }
  _convertViewportColToCharacterIndex(e, i) {
    let r = i;
    for (let n = 0; i >= n; n++) {
      let o2 = e.loadCell(n, this._workCell).getChars().length;
      this._workCell.getWidth() === 0 ? r-- : o2 > 1 && i !== n && (r += o2 - 1);
    }
    return r;
  }
  setSelection(e, i, r) {
    this._model.clearSelection(), this._removeMouseDownListeners(), this._model.selectionStart = [e, i], this._model.selectionStartLength = r, this.refresh(), this._fireEventIfSelectionChanged();
  }
  rightClickSelect(e) {
    this._isClickInSelection(e) || (this._selectWordAtCursor(e, false) && this.refresh(true), this._fireEventIfSelectionChanged());
  }
  _getWordAt(e, i, r = true, n = true) {
    if (e[0] >= this._bufferService.cols) return;
    let o2 = this._bufferService.buffer, l = o2.lines.get(e[1]);
    if (!l) return;
    let a = o2.translateBufferLineToString(e[1], false), u = this._convertViewportColToCharacterIndex(l, e[0]), h2 = u, c = e[0] - u, d = 0, _2 = 0, p = 0, m = 0;
    if (a.charAt(u) === " ") {
      for (; u > 0 && a.charAt(u - 1) === " "; ) u--;
      for (; h2 < a.length && a.charAt(h2 + 1) === " "; ) h2++;
    } else {
      let R = e[0], O = e[0];
      l.getWidth(R) === 0 && (d++, R--), l.getWidth(O) === 2 && (_2++, O++);
      let I = l.getString(O).length;
      for (I > 1 && (m += I - 1, h2 += I - 1); R > 0 && u > 0 && !this._isCharWordSeparator(l.loadCell(R - 1, this._workCell)); ) {
        l.loadCell(R - 1, this._workCell);
        let k = this._workCell.getChars().length;
        this._workCell.getWidth() === 0 ? (d++, R--) : k > 1 && (p += k - 1, u -= k - 1), u--, R--;
      }
      for (; O < l.length && h2 + 1 < a.length && !this._isCharWordSeparator(l.loadCell(O + 1, this._workCell)); ) {
        l.loadCell(O + 1, this._workCell);
        let k = this._workCell.getChars().length;
        this._workCell.getWidth() === 2 ? (_2++, O++) : k > 1 && (m += k - 1, h2 += k - 1), h2++, O++;
      }
    }
    h2++;
    let f = u + c - d + p, A = Math.min(this._bufferService.cols, h2 - u + d + _2 - p - m);
    if (!(!i && a.slice(u, h2).trim() === "")) {
      if (r && f === 0 && l.getCodePoint(0) !== 32) {
        let R = o2.lines.get(e[1] - 1);
        if (R && l.isWrapped && R.getCodePoint(this._bufferService.cols - 1) !== 32) {
          let O = this._getWordAt([this._bufferService.cols - 1, e[1] - 1], false, true, false);
          if (O) {
            let I = this._bufferService.cols - O.start;
            f -= I, A += I;
          }
        }
      }
      if (n && f + A === this._bufferService.cols && l.getCodePoint(this._bufferService.cols - 1) !== 32) {
        let R = o2.lines.get(e[1] + 1);
        if (R?.isWrapped && R.getCodePoint(0) !== 32) {
          let O = this._getWordAt([0, e[1] + 1], false, false, true);
          O && (A += O.length);
        }
      }
      return { start: f, length: A };
    }
  }
  _selectWordAt(e, i) {
    let r = this._getWordAt(e, i);
    if (r) {
      for (; r.start < 0; ) r.start += this._bufferService.cols, e[1]--;
      this._model.selectionStart = [r.start, e[1]], this._model.selectionStartLength = r.length;
    }
  }
  _selectToWordAt(e) {
    let i = this._getWordAt(e, true);
    if (i) {
      let r = e[1];
      for (; i.start < 0; ) i.start += this._bufferService.cols, r--;
      if (!this._model.areSelectionValuesReversed()) for (; i.start + i.length > this._bufferService.cols; ) i.length -= this._bufferService.cols, r++;
      this._model.selectionEnd = [this._model.areSelectionValuesReversed() ? i.start : i.start + i.length, r];
    }
  }
  _isCharWordSeparator(e) {
    return e.getWidth() === 0 ? false : this._optionsService.rawOptions.wordSeparator.indexOf(e.getChars()) >= 0;
  }
  _selectLineAt(e) {
    let i = this._bufferService.buffer.getWrappedRangeForLine(e), r = { start: { x: 0, y: i.first }, end: { x: this._bufferService.cols - 1, y: i.last } };
    this._model.selectionStart = [0, i.first], this._model.selectionEnd = void 0, this._model.selectionStartLength = ws(r, this._bufferService.cols);
  }
};
ei = M([S(3, F), S(4, ge), S(5, Dt), S(6, H), S(7, ce), S(8, ae)], ei);
var Hi = class {
  constructor() {
    this._data = {};
  }
  set(t, e, i) {
    this._data[t] || (this._data[t] = {}), this._data[t][e] = i;
  }
  get(t, e) {
    return this._data[t] ? this._data[t][e] : void 0;
  }
  clear() {
    this._data = {};
  }
};
var Wi = class {
  constructor() {
    this._color = new Hi();
    this._css = new Hi();
  }
  setCss(t, e, i) {
    this._css.set(t, e, i);
  }
  getCss(t, e) {
    return this._css.get(t, e);
  }
  setColor(t, e, i) {
    this._color.set(t, e, i);
  }
  getColor(t, e) {
    return this._color.get(t, e);
  }
  clear() {
    this._color.clear(), this._css.clear();
  }
};
var re = Object.freeze((() => {
  let s15 = [z.toColor("#2e3436"), z.toColor("#cc0000"), z.toColor("#4e9a06"), z.toColor("#c4a000"), z.toColor("#3465a4"), z.toColor("#75507b"), z.toColor("#06989a"), z.toColor("#d3d7cf"), z.toColor("#555753"), z.toColor("#ef2929"), z.toColor("#8ae234"), z.toColor("#fce94f"), z.toColor("#729fcf"), z.toColor("#ad7fa8"), z.toColor("#34e2e2"), z.toColor("#eeeeec")], t = [0, 95, 135, 175, 215, 255];
  for (let e = 0; e < 216; e++) {
    let i = t[e / 36 % 6 | 0], r = t[e / 6 % 6 | 0], n = t[e % 6];
    s15.push({ css: j.toCss(i, r, n), rgba: j.toRgba(i, r, n) });
  }
  for (let e = 0; e < 24; e++) {
    let i = 8 + e * 10;
    s15.push({ css: j.toCss(i, i, i), rgba: j.toRgba(i, i, i) });
  }
  return s15;
})());
var St = z.toColor("#ffffff");
var Ki = z.toColor("#000000");
var tl = z.toColor("#ffffff");
var il = Ki;
var Ui = { css: "rgba(255, 255, 255, 0.3)", rgba: 4294967117 };
var Qa = St;
var ti = class extends D {
  constructor(e) {
    super();
    this._optionsService = e;
    this._contrastCache = new Wi();
    this._halfContrastCache = new Wi();
    this._onChangeColors = this._register(new v());
    this.onChangeColors = this._onChangeColors.event;
    this._colors = { foreground: St, background: Ki, cursor: tl, cursorAccent: il, selectionForeground: void 0, selectionBackgroundTransparent: Ui, selectionBackgroundOpaque: U.blend(Ki, Ui), selectionInactiveBackgroundTransparent: Ui, selectionInactiveBackgroundOpaque: U.blend(Ki, Ui), scrollbarSliderBackground: U.opacity(St, 0.2), scrollbarSliderHoverBackground: U.opacity(St, 0.4), scrollbarSliderActiveBackground: U.opacity(St, 0.5), overviewRulerBorder: St, ansi: re.slice(), contrastCache: this._contrastCache, halfContrastCache: this._halfContrastCache }, this._updateRestoreColors(), this._setTheme(this._optionsService.rawOptions.theme), this._register(this._optionsService.onSpecificOptionChange("minimumContrastRatio", () => this._contrastCache.clear())), this._register(this._optionsService.onSpecificOptionChange("theme", () => this._setTheme(this._optionsService.rawOptions.theme)));
  }
  get colors() {
    return this._colors;
  }
  _setTheme(e = {}) {
    let i = this._colors;
    if (i.foreground = K(e.foreground, St), i.background = K(e.background, Ki), i.cursor = U.blend(i.background, K(e.cursor, tl)), i.cursorAccent = U.blend(i.background, K(e.cursorAccent, il)), i.selectionBackgroundTransparent = K(e.selectionBackground, Ui), i.selectionBackgroundOpaque = U.blend(i.background, i.selectionBackgroundTransparent), i.selectionInactiveBackgroundTransparent = K(e.selectionInactiveBackground, i.selectionBackgroundTransparent), i.selectionInactiveBackgroundOpaque = U.blend(i.background, i.selectionInactiveBackgroundTransparent), i.selectionForeground = e.selectionForeground ? K(e.selectionForeground, ps) : void 0, i.selectionForeground === ps && (i.selectionForeground = void 0), U.isOpaque(i.selectionBackgroundTransparent) && (i.selectionBackgroundTransparent = U.opacity(i.selectionBackgroundTransparent, 0.3)), U.isOpaque(i.selectionInactiveBackgroundTransparent) && (i.selectionInactiveBackgroundTransparent = U.opacity(i.selectionInactiveBackgroundTransparent, 0.3)), i.scrollbarSliderBackground = K(e.scrollbarSliderBackground, U.opacity(i.foreground, 0.2)), i.scrollbarSliderHoverBackground = K(e.scrollbarSliderHoverBackground, U.opacity(i.foreground, 0.4)), i.scrollbarSliderActiveBackground = K(e.scrollbarSliderActiveBackground, U.opacity(i.foreground, 0.5)), i.overviewRulerBorder = K(e.overviewRulerBorder, Qa), i.ansi = re.slice(), i.ansi[0] = K(e.black, re[0]), i.ansi[1] = K(e.red, re[1]), i.ansi[2] = K(e.green, re[2]), i.ansi[3] = K(e.yellow, re[3]), i.ansi[4] = K(e.blue, re[4]), i.ansi[5] = K(e.magenta, re[5]), i.ansi[6] = K(e.cyan, re[6]), i.ansi[7] = K(e.white, re[7]), i.ansi[8] = K(e.brightBlack, re[8]), i.ansi[9] = K(e.brightRed, re[9]), i.ansi[10] = K(e.brightGreen, re[10]), i.ansi[11] = K(e.brightYellow, re[11]), i.ansi[12] = K(e.brightBlue, re[12]), i.ansi[13] = K(e.brightMagenta, re[13]), i.ansi[14] = K(e.brightCyan, re[14]), i.ansi[15] = K(e.brightWhite, re[15]), e.extendedAnsi) {
      let r = Math.min(i.ansi.length - 16, e.extendedAnsi.length);
      for (let n = 0; n < r; n++) i.ansi[n + 16] = K(e.extendedAnsi[n], re[n + 16]);
    }
    this._contrastCache.clear(), this._halfContrastCache.clear(), this._updateRestoreColors(), this._onChangeColors.fire(this.colors);
  }
  restoreColor(e) {
    this._restoreColor(e), this._onChangeColors.fire(this.colors);
  }
  _restoreColor(e) {
    if (e === void 0) {
      for (let i = 0; i < this._restoreColors.ansi.length; ++i) this._colors.ansi[i] = this._restoreColors.ansi[i];
      return;
    }
    switch (e) {
      case 256:
        this._colors.foreground = this._restoreColors.foreground;
        break;
      case 257:
        this._colors.background = this._restoreColors.background;
        break;
      case 258:
        this._colors.cursor = this._restoreColors.cursor;
        break;
      default:
        this._colors.ansi[e] = this._restoreColors.ansi[e];
    }
  }
  modifyColors(e) {
    e(this._colors), this._onChangeColors.fire(this.colors);
  }
  _updateRestoreColors() {
    this._restoreColors = { foreground: this._colors.foreground, background: this._colors.background, cursor: this._colors.cursor, ansi: this._colors.ansi.slice() };
  }
};
ti = M([S(0, H)], ti);
function K(s15, t) {
  if (s15 !== void 0) try {
    return z.toColor(s15);
  } catch {
  }
  return t;
}
var Rs = class {
  constructor(...t) {
    this._entries = /* @__PURE__ */ new Map();
    for (let [e, i] of t) this.set(e, i);
  }
  set(t, e) {
    let i = this._entries.get(t);
    return this._entries.set(t, e), i;
  }
  forEach(t) {
    for (let [e, i] of this._entries.entries()) t(e, i);
  }
  has(t) {
    return this._entries.has(t);
  }
  get(t) {
    return this._entries.get(t);
  }
};
var ln = class {
  constructor() {
    this._services = new Rs();
    this._services.set(xt, this);
  }
  setService(t, e) {
    this._services.set(t, e);
  }
  getService(t) {
    return this._services.get(t);
  }
  createInstance(t, ...e) {
    let i = Xs(t).sort((o2, l) => o2.index - l.index), r = [];
    for (let o2 of i) {
      let l = this._services.get(o2.id);
      if (!l) throw new Error(`[createInstance] ${t.name} depends on UNKNOWN service ${o2.id._id}.`);
      r.push(l);
    }
    let n = i.length > 0 ? i[0].index : e.length;
    if (e.length !== n) throw new Error(`[createInstance] First service dependency of ${t.name} at position ${n + 1} conflicts with ${e.length} static arguments`);
    return new t(...e, ...r);
  }
};
var ec = { trace: 0, debug: 1, info: 2, warn: 3, error: 4, off: 5 };
var tc = "xterm.js: ";
var ii = class extends D {
  constructor(e) {
    super();
    this._optionsService = e;
    this._logLevel = 5;
    this._updateLogLevel(), this._register(this._optionsService.onSpecificOptionChange("logLevel", () => this._updateLogLevel())), ic = this;
  }
  get logLevel() {
    return this._logLevel;
  }
  _updateLogLevel() {
    this._logLevel = ec[this._optionsService.rawOptions.logLevel];
  }
  _evalLazyOptionalParams(e) {
    for (let i = 0; i < e.length; i++) typeof e[i] == "function" && (e[i] = e[i]());
  }
  _log(e, i, r) {
    this._evalLazyOptionalParams(r), e.call(console, (this._optionsService.options.logger ? "" : tc) + i, ...r);
  }
  trace(e, ...i) {
    this._logLevel <= 0 && this._log(this._optionsService.options.logger?.trace.bind(this._optionsService.options.logger) ?? console.log, e, i);
  }
  debug(e, ...i) {
    this._logLevel <= 1 && this._log(this._optionsService.options.logger?.debug.bind(this._optionsService.options.logger) ?? console.log, e, i);
  }
  info(e, ...i) {
    this._logLevel <= 2 && this._log(this._optionsService.options.logger?.info.bind(this._optionsService.options.logger) ?? console.info, e, i);
  }
  warn(e, ...i) {
    this._logLevel <= 3 && this._log(this._optionsService.options.logger?.warn.bind(this._optionsService.options.logger) ?? console.warn, e, i);
  }
  error(e, ...i) {
    this._logLevel <= 4 && this._log(this._optionsService.options.logger?.error.bind(this._optionsService.options.logger) ?? console.error, e, i);
  }
};
ii = M([S(0, H)], ii);
var ic;
var zi = class extends D {
  constructor(e) {
    super();
    this._maxLength = e;
    this.onDeleteEmitter = this._register(new v());
    this.onDelete = this.onDeleteEmitter.event;
    this.onInsertEmitter = this._register(new v());
    this.onInsert = this.onInsertEmitter.event;
    this.onTrimEmitter = this._register(new v());
    this.onTrim = this.onTrimEmitter.event;
    this._array = new Array(this._maxLength), this._startIndex = 0, this._length = 0;
  }
  get maxLength() {
    return this._maxLength;
  }
  set maxLength(e) {
    if (this._maxLength === e) return;
    let i = new Array(e);
    for (let r = 0; r < Math.min(e, this.length); r++) i[r] = this._array[this._getCyclicIndex(r)];
    this._array = i, this._maxLength = e, this._startIndex = 0;
  }
  get length() {
    return this._length;
  }
  set length(e) {
    if (e > this._length) for (let i = this._length; i < e; i++) this._array[i] = void 0;
    this._length = e;
  }
  get(e) {
    return this._array[this._getCyclicIndex(e)];
  }
  set(e, i) {
    this._array[this._getCyclicIndex(e)] = i;
  }
  push(e) {
    this._array[this._getCyclicIndex(this._length)] = e, this._length === this._maxLength ? (this._startIndex = ++this._startIndex % this._maxLength, this.onTrimEmitter.fire(1)) : this._length++;
  }
  recycle() {
    if (this._length !== this._maxLength) throw new Error("Can only recycle when the buffer is full");
    return this._startIndex = ++this._startIndex % this._maxLength, this.onTrimEmitter.fire(1), this._array[this._getCyclicIndex(this._length - 1)];
  }
  get isFull() {
    return this._length === this._maxLength;
  }
  pop() {
    return this._array[this._getCyclicIndex(this._length-- - 1)];
  }
  splice(e, i, ...r) {
    if (i) {
      for (let n = e; n < this._length - i; n++) this._array[this._getCyclicIndex(n)] = this._array[this._getCyclicIndex(n + i)];
      this._length -= i, this.onDeleteEmitter.fire({ index: e, amount: i });
    }
    for (let n = this._length - 1; n >= e; n--) this._array[this._getCyclicIndex(n + r.length)] = this._array[this._getCyclicIndex(n)];
    for (let n = 0; n < r.length; n++) this._array[this._getCyclicIndex(e + n)] = r[n];
    if (r.length && this.onInsertEmitter.fire({ index: e, amount: r.length }), this._length + r.length > this._maxLength) {
      let n = this._length + r.length - this._maxLength;
      this._startIndex += n, this._length = this._maxLength, this.onTrimEmitter.fire(n);
    } else this._length += r.length;
  }
  trimStart(e) {
    e > this._length && (e = this._length), this._startIndex += e, this._length -= e, this.onTrimEmitter.fire(e);
  }
  shiftElements(e, i, r) {
    if (!(i <= 0)) {
      if (e < 0 || e >= this._length) throw new Error("start argument out of range");
      if (e + r < 0) throw new Error("Cannot shift elements in list beyond index 0");
      if (r > 0) {
        for (let o2 = i - 1; o2 >= 0; o2--) this.set(e + o2 + r, this.get(e + o2));
        let n = e + i + r - this._length;
        if (n > 0) for (this._length += n; this._length > this._maxLength; ) this._length--, this._startIndex++, this.onTrimEmitter.fire(1);
      } else for (let n = 0; n < i; n++) this.set(e + n + r, this.get(e + n));
    }
  }
  _getCyclicIndex(e) {
    return (this._startIndex + e) % this._maxLength;
  }
};
var B = 3;
var X2 = Object.freeze(new De());
var an = 0;
var Ls = 2;
var Ze = class s12 {
  constructor(t, e, i = false) {
    this.isWrapped = i;
    this._combined = {};
    this._extendedAttrs = {};
    this._data = new Uint32Array(t * B);
    let r = e || q.fromCharData([0, ir, 1, 0]);
    for (let n = 0; n < t; ++n) this.setCell(n, r);
    this.length = t;
  }
  get(t) {
    let e = this._data[t * B + 0], i = e & 2097151;
    return [this._data[t * B + 1], e & 2097152 ? this._combined[t] : i ? Ce(i) : "", e >> 22, e & 2097152 ? this._combined[t].charCodeAt(this._combined[t].length - 1) : i];
  }
  set(t, e) {
    this._data[t * B + 1] = e[0], e[1].length > 1 ? (this._combined[t] = e[1], this._data[t * B + 0] = t | 2097152 | e[2] << 22) : this._data[t * B + 0] = e[1].charCodeAt(0) | e[2] << 22;
  }
  getWidth(t) {
    return this._data[t * B + 0] >> 22;
  }
  hasWidth(t) {
    return this._data[t * B + 0] & 12582912;
  }
  getFg(t) {
    return this._data[t * B + 1];
  }
  getBg(t) {
    return this._data[t * B + 2];
  }
  hasContent(t) {
    return this._data[t * B + 0] & 4194303;
  }
  getCodePoint(t) {
    let e = this._data[t * B + 0];
    return e & 2097152 ? this._combined[t].charCodeAt(this._combined[t].length - 1) : e & 2097151;
  }
  isCombined(t) {
    return this._data[t * B + 0] & 2097152;
  }
  getString(t) {
    let e = this._data[t * B + 0];
    return e & 2097152 ? this._combined[t] : e & 2097151 ? Ce(e & 2097151) : "";
  }
  isProtected(t) {
    return this._data[t * B + 2] & 536870912;
  }
  loadCell(t, e) {
    return an = t * B, e.content = this._data[an + 0], e.fg = this._data[an + 1], e.bg = this._data[an + 2], e.content & 2097152 && (e.combinedData = this._combined[t]), e.bg & 268435456 && (e.extended = this._extendedAttrs[t]), e;
  }
  setCell(t, e) {
    e.content & 2097152 && (this._combined[t] = e.combinedData), e.bg & 268435456 && (this._extendedAttrs[t] = e.extended), this._data[t * B + 0] = e.content, this._data[t * B + 1] = e.fg, this._data[t * B + 2] = e.bg;
  }
  setCellFromCodepoint(t, e, i, r) {
    r.bg & 268435456 && (this._extendedAttrs[t] = r.extended), this._data[t * B + 0] = e | i << 22, this._data[t * B + 1] = r.fg, this._data[t * B + 2] = r.bg;
  }
  addCodepointToCell(t, e, i) {
    let r = this._data[t * B + 0];
    r & 2097152 ? this._combined[t] += Ce(e) : r & 2097151 ? (this._combined[t] = Ce(r & 2097151) + Ce(e), r &= -2097152, r |= 2097152) : r = e | 1 << 22, i && (r &= -12582913, r |= i << 22), this._data[t * B + 0] = r;
  }
  insertCells(t, e, i) {
    if (t %= this.length, t && this.getWidth(t - 1) === 2 && this.setCellFromCodepoint(t - 1, 0, 1, i), e < this.length - t) {
      let r = new q();
      for (let n = this.length - t - e - 1; n >= 0; --n) this.setCell(t + e + n, this.loadCell(t + n, r));
      for (let n = 0; n < e; ++n) this.setCell(t + n, i);
    } else for (let r = t; r < this.length; ++r) this.setCell(r, i);
    this.getWidth(this.length - 1) === 2 && this.setCellFromCodepoint(this.length - 1, 0, 1, i);
  }
  deleteCells(t, e, i) {
    if (t %= this.length, e < this.length - t) {
      let r = new q();
      for (let n = 0; n < this.length - t - e; ++n) this.setCell(t + n, this.loadCell(t + e + n, r));
      for (let n = this.length - e; n < this.length; ++n) this.setCell(n, i);
    } else for (let r = t; r < this.length; ++r) this.setCell(r, i);
    t && this.getWidth(t - 1) === 2 && this.setCellFromCodepoint(t - 1, 0, 1, i), this.getWidth(t) === 0 && !this.hasContent(t) && this.setCellFromCodepoint(t, 0, 1, i);
  }
  replaceCells(t, e, i, r = false) {
    if (r) {
      for (t && this.getWidth(t - 1) === 2 && !this.isProtected(t - 1) && this.setCellFromCodepoint(t - 1, 0, 1, i), e < this.length && this.getWidth(e - 1) === 2 && !this.isProtected(e) && this.setCellFromCodepoint(e, 0, 1, i); t < e && t < this.length; ) this.isProtected(t) || this.setCell(t, i), t++;
      return;
    }
    for (t && this.getWidth(t - 1) === 2 && this.setCellFromCodepoint(t - 1, 0, 1, i), e < this.length && this.getWidth(e - 1) === 2 && this.setCellFromCodepoint(e, 0, 1, i); t < e && t < this.length; ) this.setCell(t++, i);
  }
  resize(t, e) {
    if (t === this.length) return this._data.length * 4 * Ls < this._data.buffer.byteLength;
    let i = t * B;
    if (t > this.length) {
      if (this._data.buffer.byteLength >= i * 4) this._data = new Uint32Array(this._data.buffer, 0, i);
      else {
        let r = new Uint32Array(i);
        r.set(this._data), this._data = r;
      }
      for (let r = this.length; r < t; ++r) this.setCell(r, e);
    } else {
      this._data = this._data.subarray(0, i);
      let r = Object.keys(this._combined);
      for (let o2 = 0; o2 < r.length; o2++) {
        let l = parseInt(r[o2], 10);
        l >= t && delete this._combined[l];
      }
      let n = Object.keys(this._extendedAttrs);
      for (let o2 = 0; o2 < n.length; o2++) {
        let l = parseInt(n[o2], 10);
        l >= t && delete this._extendedAttrs[l];
      }
    }
    return this.length = t, i * 4 * Ls < this._data.buffer.byteLength;
  }
  cleanupMemory() {
    if (this._data.length * 4 * Ls < this._data.buffer.byteLength) {
      let t = new Uint32Array(this._data.length);
      return t.set(this._data), this._data = t, 1;
    }
    return 0;
  }
  fill(t, e = false) {
    if (e) {
      for (let i = 0; i < this.length; ++i) this.isProtected(i) || this.setCell(i, t);
      return;
    }
    this._combined = {}, this._extendedAttrs = {};
    for (let i = 0; i < this.length; ++i) this.setCell(i, t);
  }
  copyFrom(t) {
    this.length !== t.length ? this._data = new Uint32Array(t._data) : this._data.set(t._data), this.length = t.length, this._combined = {};
    for (let e in t._combined) this._combined[e] = t._combined[e];
    this._extendedAttrs = {};
    for (let e in t._extendedAttrs) this._extendedAttrs[e] = t._extendedAttrs[e];
    this.isWrapped = t.isWrapped;
  }
  clone() {
    let t = new s12(0);
    t._data = new Uint32Array(this._data), t.length = this.length;
    for (let e in this._combined) t._combined[e] = this._combined[e];
    for (let e in this._extendedAttrs) t._extendedAttrs[e] = this._extendedAttrs[e];
    return t.isWrapped = this.isWrapped, t;
  }
  getTrimmedLength() {
    for (let t = this.length - 1; t >= 0; --t) if (this._data[t * B + 0] & 4194303) return t + (this._data[t * B + 0] >> 22);
    return 0;
  }
  getNoBgTrimmedLength() {
    for (let t = this.length - 1; t >= 0; --t) if (this._data[t * B + 0] & 4194303 || this._data[t * B + 2] & 50331648) return t + (this._data[t * B + 0] >> 22);
    return 0;
  }
  copyCellsFrom(t, e, i, r, n) {
    let o2 = t._data;
    if (n) for (let a = r - 1; a >= 0; a--) {
      for (let u = 0; u < B; u++) this._data[(i + a) * B + u] = o2[(e + a) * B + u];
      o2[(e + a) * B + 2] & 268435456 && (this._extendedAttrs[i + a] = t._extendedAttrs[e + a]);
    }
    else for (let a = 0; a < r; a++) {
      for (let u = 0; u < B; u++) this._data[(i + a) * B + u] = o2[(e + a) * B + u];
      o2[(e + a) * B + 2] & 268435456 && (this._extendedAttrs[i + a] = t._extendedAttrs[e + a]);
    }
    let l = Object.keys(t._combined);
    for (let a = 0; a < l.length; a++) {
      let u = parseInt(l[a], 10);
      u >= e && (this._combined[u - e + i] = t._combined[u]);
    }
  }
  translateToString(t, e, i, r) {
    e = e ?? 0, i = i ?? this.length, t && (i = Math.min(i, this.getTrimmedLength())), r && (r.length = 0);
    let n = "";
    for (; e < i; ) {
      let o2 = this._data[e * B + 0], l = o2 & 2097151, a = o2 & 2097152 ? this._combined[e] : l ? Ce(l) : we;
      if (n += a, r) for (let u = 0; u < a.length; ++u) r.push(e);
      e += o2 >> 22 || 1;
    }
    return r && r.push(e), n;
  }
};
function sl(s15, t, e, i, r, n) {
  let o2 = [];
  for (let l = 0; l < s15.length - 1; l++) {
    let a = l, u = s15.get(++a);
    if (!u.isWrapped) continue;
    let h2 = [s15.get(l)];
    for (; a < s15.length && u.isWrapped; ) h2.push(u), u = s15.get(++a);
    if (!n && i >= l && i < a) {
      l += h2.length - 1;
      continue;
    }
    let c = 0, d = ri(h2, c, t), _2 = 1, p = 0;
    for (; _2 < h2.length; ) {
      let f = ri(h2, _2, t), A = f - p, R = e - d, O = Math.min(A, R);
      h2[c].copyCellsFrom(h2[_2], p, d, O, false), d += O, d === e && (c++, d = 0), p += O, p === f && (_2++, p = 0), d === 0 && c !== 0 && h2[c - 1].getWidth(e - 1) === 2 && (h2[c].copyCellsFrom(h2[c - 1], e - 1, d++, 1, false), h2[c - 1].setCell(e - 1, r));
    }
    h2[c].replaceCells(d, e, r);
    let m = 0;
    for (let f = h2.length - 1; f > 0 && (f > c || h2[f].getTrimmedLength() === 0); f--) m++;
    m > 0 && (o2.push(l + h2.length - m), o2.push(m)), l += h2.length - 1;
  }
  return o2;
}
function ol(s15, t) {
  let e = [], i = 0, r = t[i], n = 0;
  for (let o2 = 0; o2 < s15.length; o2++) if (r === o2) {
    let l = t[++i];
    s15.onDeleteEmitter.fire({ index: o2 - n, amount: l }), o2 += l - 1, n += l, r = t[++i];
  } else e.push(o2);
  return { layout: e, countRemoved: n };
}
function ll(s15, t) {
  let e = [];
  for (let i = 0; i < t.length; i++) e.push(s15.get(t[i]));
  for (let i = 0; i < e.length; i++) s15.set(i, e[i]);
  s15.length = t.length;
}
function al(s15, t, e) {
  let i = [], r = s15.map((a, u) => ri(s15, u, t)).reduce((a, u) => a + u), n = 0, o2 = 0, l = 0;
  for (; l < r; ) {
    if (r - l < e) {
      i.push(r - l);
      break;
    }
    n += e;
    let a = ri(s15, o2, t);
    n > a && (n -= a, o2++);
    let u = s15[o2].getWidth(n - 1) === 2;
    u && n--;
    let h2 = u ? e - 1 : e;
    i.push(h2), l += h2;
  }
  return i;
}
function ri(s15, t, e) {
  if (t === s15.length - 1) return s15[t].getTrimmedLength();
  let i = !s15[t].hasContent(e - 1) && s15[t].getWidth(e - 1) === 1, r = s15[t + 1].getWidth(0) === 2;
  return i && r ? e - 1 : e;
}
var un = class un2 {
  constructor(t) {
    this.line = t;
    this.isDisposed = false;
    this._disposables = [];
    this._id = un2._nextId++;
    this._onDispose = this.register(new v());
    this.onDispose = this._onDispose.event;
  }
  get id() {
    return this._id;
  }
  dispose() {
    this.isDisposed || (this.isDisposed = true, this.line = -1, this._onDispose.fire(), Ne(this._disposables), this._disposables.length = 0);
  }
  register(t) {
    return this._disposables.push(t), t;
  }
};
un._nextId = 1;
var cn = un;
var ne = {};
var Je = ne.B;
ne[0] = { "`": "\u25C6", a: "\u2592", b: "\u2409", c: "\u240C", d: "\u240D", e: "\u240A", f: "\xB0", g: "\xB1", h: "\u2424", i: "\u240B", j: "\u2518", k: "\u2510", l: "\u250C", m: "\u2514", n: "\u253C", o: "\u23BA", p: "\u23BB", q: "\u2500", r: "\u23BC", s: "\u23BD", t: "\u251C", u: "\u2524", v: "\u2534", w: "\u252C", x: "\u2502", y: "\u2264", z: "\u2265", "{": "\u03C0", "|": "\u2260", "}": "\xA3", "~": "\xB7" };
ne.A = { "#": "\xA3" };
ne.B = void 0;
ne[4] = { "#": "\xA3", "@": "\xBE", "[": "ij", "\\": "\xBD", "]": "|", "{": "\xA8", "|": "f", "}": "\xBC", "~": "\xB4" };
ne.C = ne[5] = { "[": "\xC4", "\\": "\xD6", "]": "\xC5", "^": "\xDC", "`": "\xE9", "{": "\xE4", "|": "\xF6", "}": "\xE5", "~": "\xFC" };
ne.R = { "#": "\xA3", "@": "\xE0", "[": "\xB0", "\\": "\xE7", "]": "\xA7", "{": "\xE9", "|": "\xF9", "}": "\xE8", "~": "\xA8" };
ne.Q = { "@": "\xE0", "[": "\xE2", "\\": "\xE7", "]": "\xEA", "^": "\xEE", "`": "\xF4", "{": "\xE9", "|": "\xF9", "}": "\xE8", "~": "\xFB" };
ne.K = { "@": "\xA7", "[": "\xC4", "\\": "\xD6", "]": "\xDC", "{": "\xE4", "|": "\xF6", "}": "\xFC", "~": "\xDF" };
ne.Y = { "#": "\xA3", "@": "\xA7", "[": "\xB0", "\\": "\xE7", "]": "\xE9", "`": "\xF9", "{": "\xE0", "|": "\xF2", "}": "\xE8", "~": "\xEC" };
ne.E = ne[6] = { "@": "\xC4", "[": "\xC6", "\\": "\xD8", "]": "\xC5", "^": "\xDC", "`": "\xE4", "{": "\xE6", "|": "\xF8", "}": "\xE5", "~": "\xFC" };
ne.Z = { "#": "\xA3", "@": "\xA7", "[": "\xA1", "\\": "\xD1", "]": "\xBF", "{": "\xB0", "|": "\xF1", "}": "\xE7" };
ne.H = ne[7] = { "@": "\xC9", "[": "\xC4", "\\": "\xD6", "]": "\xC5", "^": "\xDC", "`": "\xE9", "{": "\xE4", "|": "\xF6", "}": "\xE5", "~": "\xFC" };
ne["="] = { "#": "\xF9", "@": "\xE0", "[": "\xE9", "\\": "\xE7", "]": "\xEA", "^": "\xEE", _: "\xE8", "`": "\xF4", "{": "\xE4", "|": "\xF6", "}": "\xFC", "~": "\xFB" };
var cl = 4294967295;
var $i = class {
  constructor(t, e, i) {
    this._hasScrollback = t;
    this._optionsService = e;
    this._bufferService = i;
    this.ydisp = 0;
    this.ybase = 0;
    this.y = 0;
    this.x = 0;
    this.tabs = {};
    this.savedY = 0;
    this.savedX = 0;
    this.savedCurAttrData = X2.clone();
    this.savedCharset = Je;
    this.markers = [];
    this._nullCell = q.fromCharData([0, ir, 1, 0]);
    this._whitespaceCell = q.fromCharData([0, we, 1, 32]);
    this._isClearing = false;
    this._memoryCleanupQueue = new Jt();
    this._memoryCleanupPosition = 0;
    this._cols = this._bufferService.cols, this._rows = this._bufferService.rows, this.lines = new zi(this._getCorrectBufferLength(this._rows)), this.scrollTop = 0, this.scrollBottom = this._rows - 1, this.setupTabStops();
  }
  getNullCell(t) {
    return t ? (this._nullCell.fg = t.fg, this._nullCell.bg = t.bg, this._nullCell.extended = t.extended) : (this._nullCell.fg = 0, this._nullCell.bg = 0, this._nullCell.extended = new rt()), this._nullCell;
  }
  getWhitespaceCell(t) {
    return t ? (this._whitespaceCell.fg = t.fg, this._whitespaceCell.bg = t.bg, this._whitespaceCell.extended = t.extended) : (this._whitespaceCell.fg = 0, this._whitespaceCell.bg = 0, this._whitespaceCell.extended = new rt()), this._whitespaceCell;
  }
  getBlankLine(t, e) {
    return new Ze(this._bufferService.cols, this.getNullCell(t), e);
  }
  get hasScrollback() {
    return this._hasScrollback && this.lines.maxLength > this._rows;
  }
  get isCursorInViewport() {
    let e = this.ybase + this.y - this.ydisp;
    return e >= 0 && e < this._rows;
  }
  _getCorrectBufferLength(t) {
    if (!this._hasScrollback) return t;
    let e = t + this._optionsService.rawOptions.scrollback;
    return e > cl ? cl : e;
  }
  fillViewportRows(t) {
    if (this.lines.length === 0) {
      t === void 0 && (t = X2);
      let e = this._rows;
      for (; e--; ) this.lines.push(this.getBlankLine(t));
    }
  }
  clear() {
    this.ydisp = 0, this.ybase = 0, this.y = 0, this.x = 0, this.lines = new zi(this._getCorrectBufferLength(this._rows)), this.scrollTop = 0, this.scrollBottom = this._rows - 1, this.setupTabStops();
  }
  resize(t, e) {
    let i = this.getNullCell(X2), r = 0, n = this._getCorrectBufferLength(e);
    if (n > this.lines.maxLength && (this.lines.maxLength = n), this.lines.length > 0) {
      if (this._cols < t) for (let l = 0; l < this.lines.length; l++) r += +this.lines.get(l).resize(t, i);
      let o2 = 0;
      if (this._rows < e) for (let l = this._rows; l < e; l++) this.lines.length < e + this.ybase && (this._optionsService.rawOptions.windowsMode || this._optionsService.rawOptions.windowsPty.backend !== void 0 || this._optionsService.rawOptions.windowsPty.buildNumber !== void 0 ? this.lines.push(new Ze(t, i)) : this.ybase > 0 && this.lines.length <= this.ybase + this.y + o2 + 1 ? (this.ybase--, o2++, this.ydisp > 0 && this.ydisp--) : this.lines.push(new Ze(t, i)));
      else for (let l = this._rows; l > e; l--) this.lines.length > e + this.ybase && (this.lines.length > this.ybase + this.y + 1 ? this.lines.pop() : (this.ybase++, this.ydisp++));
      if (n < this.lines.maxLength) {
        let l = this.lines.length - n;
        l > 0 && (this.lines.trimStart(l), this.ybase = Math.max(this.ybase - l, 0), this.ydisp = Math.max(this.ydisp - l, 0), this.savedY = Math.max(this.savedY - l, 0)), this.lines.maxLength = n;
      }
      this.x = Math.min(this.x, t - 1), this.y = Math.min(this.y, e - 1), o2 && (this.y += o2), this.savedX = Math.min(this.savedX, t - 1), this.scrollTop = 0;
    }
    if (this.scrollBottom = e - 1, this._isReflowEnabled && (this._reflow(t, e), this._cols > t)) for (let o2 = 0; o2 < this.lines.length; o2++) r += +this.lines.get(o2).resize(t, i);
    this._cols = t, this._rows = e, this._memoryCleanupQueue.clear(), r > 0.1 * this.lines.length && (this._memoryCleanupPosition = 0, this._memoryCleanupQueue.enqueue(() => this._batchedMemoryCleanup()));
  }
  _batchedMemoryCleanup() {
    let t = true;
    this._memoryCleanupPosition >= this.lines.length && (this._memoryCleanupPosition = 0, t = false);
    let e = 0;
    for (; this._memoryCleanupPosition < this.lines.length; ) if (e += this.lines.get(this._memoryCleanupPosition++).cleanupMemory(), e > 100) return true;
    return t;
  }
  get _isReflowEnabled() {
    let t = this._optionsService.rawOptions.windowsPty;
    return t && t.buildNumber ? this._hasScrollback && t.backend === "conpty" && t.buildNumber >= 21376 : this._hasScrollback && !this._optionsService.rawOptions.windowsMode;
  }
  _reflow(t, e) {
    this._cols !== t && (t > this._cols ? this._reflowLarger(t, e) : this._reflowSmaller(t, e));
  }
  _reflowLarger(t, e) {
    let i = this._optionsService.rawOptions.reflowCursorLine, r = sl(this.lines, this._cols, t, this.ybase + this.y, this.getNullCell(X2), i);
    if (r.length > 0) {
      let n = ol(this.lines, r);
      ll(this.lines, n.layout), this._reflowLargerAdjustViewport(t, e, n.countRemoved);
    }
  }
  _reflowLargerAdjustViewport(t, e, i) {
    let r = this.getNullCell(X2), n = i;
    for (; n-- > 0; ) this.ybase === 0 ? (this.y > 0 && this.y--, this.lines.length < e && this.lines.push(new Ze(t, r))) : (this.ydisp === this.ybase && this.ydisp--, this.ybase--);
    this.savedY = Math.max(this.savedY - i, 0);
  }
  _reflowSmaller(t, e) {
    let i = this._optionsService.rawOptions.reflowCursorLine, r = this.getNullCell(X2), n = [], o2 = 0;
    for (let l = this.lines.length - 1; l >= 0; l--) {
      let a = this.lines.get(l);
      if (!a || !a.isWrapped && a.getTrimmedLength() <= t) continue;
      let u = [a];
      for (; a.isWrapped && l > 0; ) a = this.lines.get(--l), u.unshift(a);
      if (!i) {
        let I = this.ybase + this.y;
        if (I >= l && I < l + u.length) continue;
      }
      let h2 = u[u.length - 1].getTrimmedLength(), c = al(u, this._cols, t), d = c.length - u.length, _2;
      this.ybase === 0 && this.y !== this.lines.length - 1 ? _2 = Math.max(0, this.y - this.lines.maxLength + d) : _2 = Math.max(0, this.lines.length - this.lines.maxLength + d);
      let p = [];
      for (let I = 0; I < d; I++) {
        let k = this.getBlankLine(X2, true);
        p.push(k);
      }
      p.length > 0 && (n.push({ start: l + u.length + o2, newLines: p }), o2 += p.length), u.push(...p);
      let m = c.length - 1, f = c[m];
      f === 0 && (m--, f = c[m]);
      let A = u.length - d - 1, R = h2;
      for (; A >= 0; ) {
        let I = Math.min(R, f);
        if (u[m] === void 0) break;
        if (u[m].copyCellsFrom(u[A], R - I, f - I, I, true), f -= I, f === 0 && (m--, f = c[m]), R -= I, R === 0) {
          A--;
          let k = Math.max(A, 0);
          R = ri(u, k, this._cols);
        }
      }
      for (let I = 0; I < u.length; I++) c[I] < t && u[I].setCell(c[I], r);
      let O = d - _2;
      for (; O-- > 0; ) this.ybase === 0 ? this.y < e - 1 ? (this.y++, this.lines.pop()) : (this.ybase++, this.ydisp++) : this.ybase < Math.min(this.lines.maxLength, this.lines.length + o2) - e && (this.ybase === this.ydisp && this.ydisp++, this.ybase++);
      this.savedY = Math.min(this.savedY + d, this.ybase + e - 1);
    }
    if (n.length > 0) {
      let l = [], a = [];
      for (let f = 0; f < this.lines.length; f++) a.push(this.lines.get(f));
      let u = this.lines.length, h2 = u - 1, c = 0, d = n[c];
      this.lines.length = Math.min(this.lines.maxLength, this.lines.length + o2);
      let _2 = 0;
      for (let f = Math.min(this.lines.maxLength - 1, u + o2 - 1); f >= 0; f--) if (d && d.start > h2 + _2) {
        for (let A = d.newLines.length - 1; A >= 0; A--) this.lines.set(f--, d.newLines[A]);
        f++, l.push({ index: h2 + 1, amount: d.newLines.length }), _2 += d.newLines.length, d = n[++c];
      } else this.lines.set(f, a[h2--]);
      let p = 0;
      for (let f = l.length - 1; f >= 0; f--) l[f].index += p, this.lines.onInsertEmitter.fire(l[f]), p += l[f].amount;
      let m = Math.max(0, u + o2 - this.lines.maxLength);
      m > 0 && this.lines.onTrimEmitter.fire(m);
    }
  }
  translateBufferLineToString(t, e, i = 0, r) {
    let n = this.lines.get(t);
    return n ? n.translateToString(e, i, r) : "";
  }
  getWrappedRangeForLine(t) {
    let e = t, i = t;
    for (; e > 0 && this.lines.get(e).isWrapped; ) e--;
    for (; i + 1 < this.lines.length && this.lines.get(i + 1).isWrapped; ) i++;
    return { first: e, last: i };
  }
  setupTabStops(t) {
    for (t != null ? this.tabs[t] || (t = this.prevStop(t)) : (this.tabs = {}, t = 0); t < this._cols; t += this._optionsService.rawOptions.tabStopWidth) this.tabs[t] = true;
  }
  prevStop(t) {
    for (t == null && (t = this.x); !this.tabs[--t] && t > 0; ) ;
    return t >= this._cols ? this._cols - 1 : t < 0 ? 0 : t;
  }
  nextStop(t) {
    for (t == null && (t = this.x); !this.tabs[++t] && t < this._cols; ) ;
    return t >= this._cols ? this._cols - 1 : t < 0 ? 0 : t;
  }
  clearMarkers(t) {
    this._isClearing = true;
    for (let e = 0; e < this.markers.length; e++) this.markers[e].line === t && (this.markers[e].dispose(), this.markers.splice(e--, 1));
    this._isClearing = false;
  }
  clearAllMarkers() {
    this._isClearing = true;
    for (let t = 0; t < this.markers.length; t++) this.markers[t].dispose();
    this.markers.length = 0, this._isClearing = false;
  }
  addMarker(t) {
    let e = new cn(t);
    return this.markers.push(e), e.register(this.lines.onTrim((i) => {
      e.line -= i, e.line < 0 && e.dispose();
    })), e.register(this.lines.onInsert((i) => {
      e.line >= i.index && (e.line += i.amount);
    })), e.register(this.lines.onDelete((i) => {
      e.line >= i.index && e.line < i.index + i.amount && e.dispose(), e.line > i.index && (e.line -= i.amount);
    })), e.register(e.onDispose(() => this._removeMarker(e))), e;
  }
  _removeMarker(t) {
    this._isClearing || this.markers.splice(this.markers.indexOf(t), 1);
  }
};
var hn = class extends D {
  constructor(e, i) {
    super();
    this._optionsService = e;
    this._bufferService = i;
    this._onBufferActivate = this._register(new v());
    this.onBufferActivate = this._onBufferActivate.event;
    this.reset(), this._register(this._optionsService.onSpecificOptionChange("scrollback", () => this.resize(this._bufferService.cols, this._bufferService.rows))), this._register(this._optionsService.onSpecificOptionChange("tabStopWidth", () => this.setupTabStops()));
  }
  reset() {
    this._normal = new $i(true, this._optionsService, this._bufferService), this._normal.fillViewportRows(), this._alt = new $i(false, this._optionsService, this._bufferService), this._activeBuffer = this._normal, this._onBufferActivate.fire({ activeBuffer: this._normal, inactiveBuffer: this._alt }), this.setupTabStops();
  }
  get alt() {
    return this._alt;
  }
  get active() {
    return this._activeBuffer;
  }
  get normal() {
    return this._normal;
  }
  activateNormalBuffer() {
    this._activeBuffer !== this._normal && (this._normal.x = this._alt.x, this._normal.y = this._alt.y, this._alt.clearAllMarkers(), this._alt.clear(), this._activeBuffer = this._normal, this._onBufferActivate.fire({ activeBuffer: this._normal, inactiveBuffer: this._alt }));
  }
  activateAltBuffer(e) {
    this._activeBuffer !== this._alt && (this._alt.fillViewportRows(e), this._alt.x = this._normal.x, this._alt.y = this._normal.y, this._activeBuffer = this._alt, this._onBufferActivate.fire({ activeBuffer: this._alt, inactiveBuffer: this._normal }));
  }
  resize(e, i) {
    this._normal.resize(e, i), this._alt.resize(e, i), this.setupTabStops(e);
  }
  setupTabStops(e) {
    this._normal.setupTabStops(e), this._alt.setupTabStops(e);
  }
};
var ks = 2;
var Cs = 1;
var ni = class extends D {
  constructor(e) {
    super();
    this.isUserScrolling = false;
    this._onResize = this._register(new v());
    this.onResize = this._onResize.event;
    this._onScroll = this._register(new v());
    this.onScroll = this._onScroll.event;
    this.cols = Math.max(e.rawOptions.cols || 0, ks), this.rows = Math.max(e.rawOptions.rows || 0, Cs), this.buffers = this._register(new hn(e, this)), this._register(this.buffers.onBufferActivate((i) => {
      this._onScroll.fire(i.activeBuffer.ydisp);
    }));
  }
  get buffer() {
    return this.buffers.active;
  }
  resize(e, i) {
    let r = this.cols !== e, n = this.rows !== i;
    this.cols = e, this.rows = i, this.buffers.resize(e, i), this._onResize.fire({ cols: e, rows: i, colsChanged: r, rowsChanged: n });
  }
  reset() {
    this.buffers.reset(), this.isUserScrolling = false;
  }
  scroll(e, i = false) {
    let r = this.buffer, n;
    n = this._cachedBlankLine, (!n || n.length !== this.cols || n.getFg(0) !== e.fg || n.getBg(0) !== e.bg) && (n = r.getBlankLine(e, i), this._cachedBlankLine = n), n.isWrapped = i;
    let o2 = r.ybase + r.scrollTop, l = r.ybase + r.scrollBottom;
    if (r.scrollTop === 0) {
      let a = r.lines.isFull;
      l === r.lines.length - 1 ? a ? r.lines.recycle().copyFrom(n) : r.lines.push(n.clone()) : r.lines.splice(l + 1, 0, n.clone()), a ? this.isUserScrolling && (r.ydisp = Math.max(r.ydisp - 1, 0)) : (r.ybase++, this.isUserScrolling || r.ydisp++);
    } else {
      let a = l - o2 + 1;
      r.lines.shiftElements(o2 + 1, a - 1, -1), r.lines.set(l, n.clone());
    }
    this.isUserScrolling || (r.ydisp = r.ybase), this._onScroll.fire(r.ydisp);
  }
  scrollLines(e, i) {
    let r = this.buffer;
    if (e < 0) {
      if (r.ydisp === 0) return;
      this.isUserScrolling = true;
    } else e + r.ydisp >= r.ybase && (this.isUserScrolling = false);
    let n = r.ydisp;
    r.ydisp = Math.max(Math.min(r.ydisp + e, r.ybase), 0), n !== r.ydisp && (i || this._onScroll.fire(r.ydisp));
  }
};
ni = M([S(0, H)], ni);
var si = { cols: 80, rows: 24, cursorBlink: false, cursorStyle: "block", cursorWidth: 1, cursorInactiveStyle: "outline", customGlyphs: true, drawBoldTextInBrightColors: true, documentOverride: null, fastScrollModifier: "alt", fastScrollSensitivity: 5, fontFamily: "monospace", fontSize: 15, fontWeight: "normal", fontWeightBold: "bold", ignoreBracketedPasteMode: false, lineHeight: 1, letterSpacing: 0, linkHandler: null, logLevel: "info", logger: null, scrollback: 1e3, scrollOnEraseInDisplay: false, scrollOnUserInput: true, scrollSensitivity: 1, screenReaderMode: false, smoothScrollDuration: 0, macOptionIsMeta: false, macOptionClickForcesSelection: false, minimumContrastRatio: 1, disableStdin: false, allowProposedApi: false, allowTransparency: false, tabStopWidth: 8, theme: {}, reflowCursorLine: false, rescaleOverlappingGlyphs: false, rightClickSelectsWord: Zt, windowOptions: {}, windowsMode: false, windowsPty: {}, wordSeparator: " ()[]{}',\"`", altClickMovesCursor: true, convertEol: false, termName: "xterm", cancelEvents: false, overviewRuler: {} };
var nc = ["normal", "bold", "100", "200", "300", "400", "500", "600", "700", "800", "900"];
var dn = class extends D {
  constructor(e) {
    super();
    this._onOptionChange = this._register(new v());
    this.onOptionChange = this._onOptionChange.event;
    let i = { ...si };
    for (let r in e) if (r in i) try {
      let n = e[r];
      i[r] = this._sanitizeAndValidateOption(r, n);
    } catch (n) {
      console.error(n);
    }
    this.rawOptions = i, this.options = { ...i }, this._setupOptions(), this._register(C(() => {
      this.rawOptions.linkHandler = null, this.rawOptions.documentOverride = null;
    }));
  }
  onSpecificOptionChange(e, i) {
    return this.onOptionChange((r) => {
      r === e && i(this.rawOptions[e]);
    });
  }
  onMultipleOptionChange(e, i) {
    return this.onOptionChange((r) => {
      e.indexOf(r) !== -1 && i();
    });
  }
  _setupOptions() {
    let e = (r) => {
      if (!(r in si)) throw new Error(`No option with key "${r}"`);
      return this.rawOptions[r];
    }, i = (r, n) => {
      if (!(r in si)) throw new Error(`No option with key "${r}"`);
      n = this._sanitizeAndValidateOption(r, n), this.rawOptions[r] !== n && (this.rawOptions[r] = n, this._onOptionChange.fire(r));
    };
    for (let r in this.rawOptions) {
      let n = { get: e.bind(this, r), set: i.bind(this, r) };
      Object.defineProperty(this.options, r, n);
    }
  }
  _sanitizeAndValidateOption(e, i) {
    switch (e) {
      case "cursorStyle":
        if (i || (i = si[e]), !sc(i)) throw new Error(`"${i}" is not a valid value for ${e}`);
        break;
      case "wordSeparator":
        i || (i = si[e]);
        break;
      case "fontWeight":
      case "fontWeightBold":
        if (typeof i == "number" && 1 <= i && i <= 1e3) break;
        i = nc.includes(i) ? i : si[e];
        break;
      case "cursorWidth":
        i = Math.floor(i);
      case "lineHeight":
      case "tabStopWidth":
        if (i < 1) throw new Error(`${e} cannot be less than 1, value: ${i}`);
        break;
      case "minimumContrastRatio":
        i = Math.max(1, Math.min(21, Math.round(i * 10) / 10));
        break;
      case "scrollback":
        if (i = Math.min(i, 4294967295), i < 0) throw new Error(`${e} cannot be less than 0, value: ${i}`);
        break;
      case "fastScrollSensitivity":
      case "scrollSensitivity":
        if (i <= 0) throw new Error(`${e} cannot be less than or equal to 0, value: ${i}`);
        break;
      case "rows":
      case "cols":
        if (!i && i !== 0) throw new Error(`${e} must be numeric, value: ${i}`);
        break;
      case "windowsPty":
        i = i ?? {};
        break;
    }
    return i;
  }
};
function sc(s15) {
  return s15 === "block" || s15 === "underline" || s15 === "bar";
}
function oi(s15, t = 5) {
  if (typeof s15 != "object") return s15;
  let e = Array.isArray(s15) ? [] : {};
  for (let i in s15) e[i] = t <= 1 ? s15[i] : s15[i] && oi(s15[i], t - 1);
  return e;
}
var ul = Object.freeze({ insertMode: false });
var hl = Object.freeze({ applicationCursorKeys: false, applicationKeypad: false, bracketedPasteMode: false, cursorBlink: void 0, cursorStyle: void 0, origin: false, reverseWraparound: false, sendFocus: false, synchronizedOutput: false, wraparound: true });
var li = class extends D {
  constructor(e, i, r) {
    super();
    this._bufferService = e;
    this._logService = i;
    this._optionsService = r;
    this.isCursorInitialized = false;
    this.isCursorHidden = false;
    this._onData = this._register(new v());
    this.onData = this._onData.event;
    this._onUserInput = this._register(new v());
    this.onUserInput = this._onUserInput.event;
    this._onBinary = this._register(new v());
    this.onBinary = this._onBinary.event;
    this._onRequestScrollToBottom = this._register(new v());
    this.onRequestScrollToBottom = this._onRequestScrollToBottom.event;
    this.modes = oi(ul), this.decPrivateModes = oi(hl);
  }
  reset() {
    this.modes = oi(ul), this.decPrivateModes = oi(hl);
  }
  triggerDataEvent(e, i = false) {
    if (this._optionsService.rawOptions.disableStdin) return;
    let r = this._bufferService.buffer;
    i && this._optionsService.rawOptions.scrollOnUserInput && r.ybase !== r.ydisp && this._onRequestScrollToBottom.fire(), i && this._onUserInput.fire(), this._logService.debug(`sending data "${e}"`), this._logService.trace("sending data (codes)", () => e.split("").map((n) => n.charCodeAt(0))), this._onData.fire(e);
  }
  triggerBinaryEvent(e) {
    this._optionsService.rawOptions.disableStdin || (this._logService.debug(`sending binary "${e}"`), this._logService.trace("sending binary (codes)", () => e.split("").map((i) => i.charCodeAt(0))), this._onBinary.fire(e));
  }
};
li = M([S(0, F), S(1, nr), S(2, H)], li);
var dl = { NONE: { events: 0, restrict: () => false }, X10: { events: 1, restrict: (s15) => s15.button === 4 || s15.action !== 1 ? false : (s15.ctrl = false, s15.alt = false, s15.shift = false, true) }, VT200: { events: 19, restrict: (s15) => s15.action !== 32 }, DRAG: { events: 23, restrict: (s15) => !(s15.action === 32 && s15.button === 3) }, ANY: { events: 31, restrict: (s15) => true } };
function Ms(s15, t) {
  let e = (s15.ctrl ? 16 : 0) | (s15.shift ? 4 : 0) | (s15.alt ? 8 : 0);
  return s15.button === 4 ? (e |= 64, e |= s15.action) : (e |= s15.button & 3, s15.button & 4 && (e |= 64), s15.button & 8 && (e |= 128), s15.action === 32 ? e |= 32 : s15.action === 0 && !t && (e |= 3)), e;
}
var Ps = String.fromCharCode;
var fl = { DEFAULT: (s15) => {
  let t = [Ms(s15, false) + 32, s15.col + 32, s15.row + 32];
  return t[0] > 255 || t[1] > 255 || t[2] > 255 ? "" : `\x1B[M${Ps(t[0])}${Ps(t[1])}${Ps(t[2])}`;
}, SGR: (s15) => {
  let t = s15.action === 0 && s15.button !== 4 ? "m" : "M";
  return `\x1B[<${Ms(s15, true)};${s15.col};${s15.row}${t}`;
}, SGR_PIXELS: (s15) => {
  let t = s15.action === 0 && s15.button !== 4 ? "m" : "M";
  return `\x1B[<${Ms(s15, true)};${s15.x};${s15.y}${t}`;
} };
var ai = class extends D {
  constructor(e, i, r) {
    super();
    this._bufferService = e;
    this._coreService = i;
    this._optionsService = r;
    this._protocols = {};
    this._encodings = {};
    this._activeProtocol = "";
    this._activeEncoding = "";
    this._lastEvent = null;
    this._wheelPartialScroll = 0;
    this._onProtocolChange = this._register(new v());
    this.onProtocolChange = this._onProtocolChange.event;
    for (let n of Object.keys(dl)) this.addProtocol(n, dl[n]);
    for (let n of Object.keys(fl)) this.addEncoding(n, fl[n]);
    this.reset();
  }
  addProtocol(e, i) {
    this._protocols[e] = i;
  }
  addEncoding(e, i) {
    this._encodings[e] = i;
  }
  get activeProtocol() {
    return this._activeProtocol;
  }
  get areMouseEventsActive() {
    return this._protocols[this._activeProtocol].events !== 0;
  }
  set activeProtocol(e) {
    if (!this._protocols[e]) throw new Error(`unknown protocol "${e}"`);
    this._activeProtocol = e, this._onProtocolChange.fire(this._protocols[e].events);
  }
  get activeEncoding() {
    return this._activeEncoding;
  }
  set activeEncoding(e) {
    if (!this._encodings[e]) throw new Error(`unknown encoding "${e}"`);
    this._activeEncoding = e;
  }
  reset() {
    this.activeProtocol = "NONE", this.activeEncoding = "DEFAULT", this._lastEvent = null, this._wheelPartialScroll = 0;
  }
  consumeWheelEvent(e, i, r) {
    if (e.deltaY === 0 || e.shiftKey || i === void 0 || r === void 0) return 0;
    let n = i / r, o2 = this._applyScrollModifier(e.deltaY, e);
    return e.deltaMode === WheelEvent.DOM_DELTA_PIXEL ? (o2 /= n + 0, Math.abs(e.deltaY) < 50 && (o2 *= 0.3), this._wheelPartialScroll += o2, o2 = Math.floor(Math.abs(this._wheelPartialScroll)) * (this._wheelPartialScroll > 0 ? 1 : -1), this._wheelPartialScroll %= 1) : e.deltaMode === WheelEvent.DOM_DELTA_PAGE && (o2 *= this._bufferService.rows), o2;
  }
  _applyScrollModifier(e, i) {
    return i.altKey || i.ctrlKey || i.shiftKey ? e * this._optionsService.rawOptions.fastScrollSensitivity * this._optionsService.rawOptions.scrollSensitivity : e * this._optionsService.rawOptions.scrollSensitivity;
  }
  triggerMouseEvent(e) {
    if (e.col < 0 || e.col >= this._bufferService.cols || e.row < 0 || e.row >= this._bufferService.rows || e.button === 4 && e.action === 32 || e.button === 3 && e.action !== 32 || e.button !== 4 && (e.action === 2 || e.action === 3) || (e.col++, e.row++, e.action === 32 && this._lastEvent && this._equalEvents(this._lastEvent, e, this._activeEncoding === "SGR_PIXELS")) || !this._protocols[this._activeProtocol].restrict(e)) return false;
    let i = this._encodings[this._activeEncoding](e);
    return i && (this._activeEncoding === "DEFAULT" ? this._coreService.triggerBinaryEvent(i) : this._coreService.triggerDataEvent(i, true)), this._lastEvent = e, true;
  }
  explainEvents(e) {
    return { down: !!(e & 1), up: !!(e & 2), drag: !!(e & 4), move: !!(e & 8), wheel: !!(e & 16) };
  }
  _equalEvents(e, i, r) {
    if (r) {
      if (e.x !== i.x || e.y !== i.y) return false;
    } else if (e.col !== i.col || e.row !== i.row) return false;
    return !(e.button !== i.button || e.action !== i.action || e.ctrl !== i.ctrl || e.alt !== i.alt || e.shift !== i.shift);
  }
};
ai = M([S(0, F), S(1, ge), S(2, H)], ai);
var Os = [[768, 879], [1155, 1158], [1160, 1161], [1425, 1469], [1471, 1471], [1473, 1474], [1476, 1477], [1479, 1479], [1536, 1539], [1552, 1557], [1611, 1630], [1648, 1648], [1750, 1764], [1767, 1768], [1770, 1773], [1807, 1807], [1809, 1809], [1840, 1866], [1958, 1968], [2027, 2035], [2305, 2306], [2364, 2364], [2369, 2376], [2381, 2381], [2385, 2388], [2402, 2403], [2433, 2433], [2492, 2492], [2497, 2500], [2509, 2509], [2530, 2531], [2561, 2562], [2620, 2620], [2625, 2626], [2631, 2632], [2635, 2637], [2672, 2673], [2689, 2690], [2748, 2748], [2753, 2757], [2759, 2760], [2765, 2765], [2786, 2787], [2817, 2817], [2876, 2876], [2879, 2879], [2881, 2883], [2893, 2893], [2902, 2902], [2946, 2946], [3008, 3008], [3021, 3021], [3134, 3136], [3142, 3144], [3146, 3149], [3157, 3158], [3260, 3260], [3263, 3263], [3270, 3270], [3276, 3277], [3298, 3299], [3393, 3395], [3405, 3405], [3530, 3530], [3538, 3540], [3542, 3542], [3633, 3633], [3636, 3642], [3655, 3662], [3761, 3761], [3764, 3769], [3771, 3772], [3784, 3789], [3864, 3865], [3893, 3893], [3895, 3895], [3897, 3897], [3953, 3966], [3968, 3972], [3974, 3975], [3984, 3991], [3993, 4028], [4038, 4038], [4141, 4144], [4146, 4146], [4150, 4151], [4153, 4153], [4184, 4185], [4448, 4607], [4959, 4959], [5906, 5908], [5938, 5940], [5970, 5971], [6002, 6003], [6068, 6069], [6071, 6077], [6086, 6086], [6089, 6099], [6109, 6109], [6155, 6157], [6313, 6313], [6432, 6434], [6439, 6440], [6450, 6450], [6457, 6459], [6679, 6680], [6912, 6915], [6964, 6964], [6966, 6970], [6972, 6972], [6978, 6978], [7019, 7027], [7616, 7626], [7678, 7679], [8203, 8207], [8234, 8238], [8288, 8291], [8298, 8303], [8400, 8431], [12330, 12335], [12441, 12442], [43014, 43014], [43019, 43019], [43045, 43046], [64286, 64286], [65024, 65039], [65056, 65059], [65279, 65279], [65529, 65531]];
var ac = [[68097, 68099], [68101, 68102], [68108, 68111], [68152, 68154], [68159, 68159], [119143, 119145], [119155, 119170], [119173, 119179], [119210, 119213], [119362, 119364], [917505, 917505], [917536, 917631], [917760, 917999]];
var se;
function cc(s15, t) {
  let e = 0, i = t.length - 1, r;
  if (s15 < t[0][0] || s15 > t[i][1]) return false;
  for (; i >= e; ) if (r = e + i >> 1, s15 > t[r][1]) e = r + 1;
  else if (s15 < t[r][0]) i = r - 1;
  else return true;
  return false;
}
var fn = class {
  constructor() {
    this.version = "6";
    if (!se) {
      se = new Uint8Array(65536), se.fill(1), se[0] = 0, se.fill(0, 1, 32), se.fill(0, 127, 160), se.fill(2, 4352, 4448), se[9001] = 2, se[9002] = 2, se.fill(2, 11904, 42192), se[12351] = 1, se.fill(2, 44032, 55204), se.fill(2, 63744, 64256), se.fill(2, 65040, 65050), se.fill(2, 65072, 65136), se.fill(2, 65280, 65377), se.fill(2, 65504, 65511);
      for (let t = 0; t < Os.length; ++t) se.fill(0, Os[t][0], Os[t][1] + 1);
    }
  }
  wcwidth(t) {
    return t < 32 ? 0 : t < 127 ? 1 : t < 65536 ? se[t] : cc(t, ac) ? 0 : t >= 131072 && t <= 196605 || t >= 196608 && t <= 262141 ? 2 : 1;
  }
  charProperties(t, e) {
    let i = this.wcwidth(t), r = i === 0 && e !== 0;
    if (r) {
      let n = Ae.extractWidth(e);
      n === 0 ? r = false : n > i && (i = n);
    }
    return Ae.createPropertyValue(0, i, r);
  }
};
var Ae = class s13 {
  constructor() {
    this._providers = /* @__PURE__ */ Object.create(null);
    this._active = "";
    this._onChange = new v();
    this.onChange = this._onChange.event;
    let t = new fn();
    this.register(t), this._active = t.version, this._activeProvider = t;
  }
  static extractShouldJoin(t) {
    return (t & 1) !== 0;
  }
  static extractWidth(t) {
    return t >> 1 & 3;
  }
  static extractCharKind(t) {
    return t >> 3;
  }
  static createPropertyValue(t, e, i = false) {
    return (t & 16777215) << 3 | (e & 3) << 1 | (i ? 1 : 0);
  }
  dispose() {
    this._onChange.dispose();
  }
  get versions() {
    return Object.keys(this._providers);
  }
  get activeVersion() {
    return this._active;
  }
  set activeVersion(t) {
    if (!this._providers[t]) throw new Error(`unknown Unicode version "${t}"`);
    this._active = t, this._activeProvider = this._providers[t], this._onChange.fire(t);
  }
  register(t) {
    this._providers[t.version] = t;
  }
  wcwidth(t) {
    return this._activeProvider.wcwidth(t);
  }
  getStringCellWidth(t) {
    let e = 0, i = 0, r = t.length;
    for (let n = 0; n < r; ++n) {
      let o2 = t.charCodeAt(n);
      if (55296 <= o2 && o2 <= 56319) {
        if (++n >= r) return e + this.wcwidth(o2);
        let u = t.charCodeAt(n);
        56320 <= u && u <= 57343 ? o2 = (o2 - 55296) * 1024 + u - 56320 + 65536 : e += this.wcwidth(u);
      }
      let l = this.charProperties(o2, i), a = s13.extractWidth(l);
      s13.extractShouldJoin(l) && (a -= s13.extractWidth(i)), e += a, i = l;
    }
    return e;
  }
  charProperties(t, e) {
    return this._activeProvider.charProperties(t, e);
  }
};
var pn = class {
  constructor() {
    this.glevel = 0;
    this._charsets = [];
  }
  reset() {
    this.charset = void 0, this._charsets = [], this.glevel = 0;
  }
  setgLevel(t) {
    this.glevel = t, this.charset = this._charsets[t];
  }
  setgCharset(t, e) {
    this._charsets[t] = e, this.glevel === t && (this.charset = e);
  }
};
function Bs(s15) {
  let e = s15.buffer.lines.get(s15.buffer.ybase + s15.buffer.y - 1)?.get(s15.cols - 1), i = s15.buffer.lines.get(s15.buffer.ybase + s15.buffer.y);
  i && e && (i.isWrapped = e[3] !== 0 && e[3] !== 32);
}
var Vi = 2147483647;
var uc = 256;
var ci = class s14 {
  constructor(t = 32, e = 32) {
    this.maxLength = t;
    this.maxSubParamsLength = e;
    if (e > uc) throw new Error("maxSubParamsLength must not be greater than 256");
    this.params = new Int32Array(t), this.length = 0, this._subParams = new Int32Array(e), this._subParamsLength = 0, this._subParamsIdx = new Uint16Array(t), this._rejectDigits = false, this._rejectSubDigits = false, this._digitIsSub = false;
  }
  static fromArray(t) {
    let e = new s14();
    if (!t.length) return e;
    for (let i = Array.isArray(t[0]) ? 1 : 0; i < t.length; ++i) {
      let r = t[i];
      if (Array.isArray(r)) for (let n = 0; n < r.length; ++n) e.addSubParam(r[n]);
      else e.addParam(r);
    }
    return e;
  }
  clone() {
    let t = new s14(this.maxLength, this.maxSubParamsLength);
    return t.params.set(this.params), t.length = this.length, t._subParams.set(this._subParams), t._subParamsLength = this._subParamsLength, t._subParamsIdx.set(this._subParamsIdx), t._rejectDigits = this._rejectDigits, t._rejectSubDigits = this._rejectSubDigits, t._digitIsSub = this._digitIsSub, t;
  }
  toArray() {
    let t = [];
    for (let e = 0; e < this.length; ++e) {
      t.push(this.params[e]);
      let i = this._subParamsIdx[e] >> 8, r = this._subParamsIdx[e] & 255;
      r - i > 0 && t.push(Array.prototype.slice.call(this._subParams, i, r));
    }
    return t;
  }
  reset() {
    this.length = 0, this._subParamsLength = 0, this._rejectDigits = false, this._rejectSubDigits = false, this._digitIsSub = false;
  }
  addParam(t) {
    if (this._digitIsSub = false, this.length >= this.maxLength) {
      this._rejectDigits = true;
      return;
    }
    if (t < -1) throw new Error("values lesser than -1 are not allowed");
    this._subParamsIdx[this.length] = this._subParamsLength << 8 | this._subParamsLength, this.params[this.length++] = t > Vi ? Vi : t;
  }
  addSubParam(t) {
    if (this._digitIsSub = true, !!this.length) {
      if (this._rejectDigits || this._subParamsLength >= this.maxSubParamsLength) {
        this._rejectSubDigits = true;
        return;
      }
      if (t < -1) throw new Error("values lesser than -1 are not allowed");
      this._subParams[this._subParamsLength++] = t > Vi ? Vi : t, this._subParamsIdx[this.length - 1]++;
    }
  }
  hasSubParams(t) {
    return (this._subParamsIdx[t] & 255) - (this._subParamsIdx[t] >> 8) > 0;
  }
  getSubParams(t) {
    let e = this._subParamsIdx[t] >> 8, i = this._subParamsIdx[t] & 255;
    return i - e > 0 ? this._subParams.subarray(e, i) : null;
  }
  getSubParamsAll() {
    let t = {};
    for (let e = 0; e < this.length; ++e) {
      let i = this._subParamsIdx[e] >> 8, r = this._subParamsIdx[e] & 255;
      r - i > 0 && (t[e] = this._subParams.slice(i, r));
    }
    return t;
  }
  addDigit(t) {
    let e;
    if (this._rejectDigits || !(e = this._digitIsSub ? this._subParamsLength : this.length) || this._digitIsSub && this._rejectSubDigits) return;
    let i = this._digitIsSub ? this._subParams : this.params, r = i[e - 1];
    i[e - 1] = ~r ? Math.min(r * 10 + t, Vi) : t;
  }
};
var qi = [];
var mn = class {
  constructor() {
    this._state = 0;
    this._active = qi;
    this._id = -1;
    this._handlers = /* @__PURE__ */ Object.create(null);
    this._handlerFb = () => {
    };
    this._stack = { paused: false, loopPosition: 0, fallThrough: false };
  }
  registerHandler(t, e) {
    this._handlers[t] === void 0 && (this._handlers[t] = []);
    let i = this._handlers[t];
    return i.push(e), { dispose: () => {
      let r = i.indexOf(e);
      r !== -1 && i.splice(r, 1);
    } };
  }
  clearHandler(t) {
    this._handlers[t] && delete this._handlers[t];
  }
  setHandlerFallback(t) {
    this._handlerFb = t;
  }
  dispose() {
    this._handlers = /* @__PURE__ */ Object.create(null), this._handlerFb = () => {
    }, this._active = qi;
  }
  reset() {
    if (this._state === 2) for (let t = this._stack.paused ? this._stack.loopPosition - 1 : this._active.length - 1; t >= 0; --t) this._active[t].end(false);
    this._stack.paused = false, this._active = qi, this._id = -1, this._state = 0;
  }
  _start() {
    if (this._active = this._handlers[this._id] || qi, !this._active.length) this._handlerFb(this._id, "START");
    else for (let t = this._active.length - 1; t >= 0; t--) this._active[t].start();
  }
  _put(t, e, i) {
    if (!this._active.length) this._handlerFb(this._id, "PUT", It(t, e, i));
    else for (let r = this._active.length - 1; r >= 0; r--) this._active[r].put(t, e, i);
  }
  start() {
    this.reset(), this._state = 1;
  }
  put(t, e, i) {
    if (this._state !== 3) {
      if (this._state === 1) for (; e < i; ) {
        let r = t[e++];
        if (r === 59) {
          this._state = 2, this._start();
          break;
        }
        if (r < 48 || 57 < r) {
          this._state = 3;
          return;
        }
        this._id === -1 && (this._id = 0), this._id = this._id * 10 + r - 48;
      }
      this._state === 2 && i - e > 0 && this._put(t, e, i);
    }
  }
  end(t, e = true) {
    if (this._state !== 0) {
      if (this._state !== 3) if (this._state === 1 && this._start(), !this._active.length) this._handlerFb(this._id, "END", t);
      else {
        let i = false, r = this._active.length - 1, n = false;
        if (this._stack.paused && (r = this._stack.loopPosition - 1, i = e, n = this._stack.fallThrough, this._stack.paused = false), !n && i === false) {
          for (; r >= 0 && (i = this._active[r].end(t), i !== true); r--) if (i instanceof Promise) return this._stack.paused = true, this._stack.loopPosition = r, this._stack.fallThrough = false, i;
          r--;
        }
        for (; r >= 0; r--) if (i = this._active[r].end(false), i instanceof Promise) return this._stack.paused = true, this._stack.loopPosition = r, this._stack.fallThrough = true, i;
      }
      this._active = qi, this._id = -1, this._state = 0;
    }
  }
};
var pe = class {
  constructor(t) {
    this._handler = t;
    this._data = "";
    this._hitLimit = false;
  }
  start() {
    this._data = "", this._hitLimit = false;
  }
  put(t, e, i) {
    this._hitLimit || (this._data += It(t, e, i), this._data.length > 1e7 && (this._data = "", this._hitLimit = true));
  }
  end(t) {
    let e = false;
    if (this._hitLimit) e = false;
    else if (t && (e = this._handler(this._data), e instanceof Promise)) return e.then((i) => (this._data = "", this._hitLimit = false, i));
    return this._data = "", this._hitLimit = false, e;
  }
};
var Yi = [];
var _n = class {
  constructor() {
    this._handlers = /* @__PURE__ */ Object.create(null);
    this._active = Yi;
    this._ident = 0;
    this._handlerFb = () => {
    };
    this._stack = { paused: false, loopPosition: 0, fallThrough: false };
  }
  dispose() {
    this._handlers = /* @__PURE__ */ Object.create(null), this._handlerFb = () => {
    }, this._active = Yi;
  }
  registerHandler(t, e) {
    this._handlers[t] === void 0 && (this._handlers[t] = []);
    let i = this._handlers[t];
    return i.push(e), { dispose: () => {
      let r = i.indexOf(e);
      r !== -1 && i.splice(r, 1);
    } };
  }
  clearHandler(t) {
    this._handlers[t] && delete this._handlers[t];
  }
  setHandlerFallback(t) {
    this._handlerFb = t;
  }
  reset() {
    if (this._active.length) for (let t = this._stack.paused ? this._stack.loopPosition - 1 : this._active.length - 1; t >= 0; --t) this._active[t].unhook(false);
    this._stack.paused = false, this._active = Yi, this._ident = 0;
  }
  hook(t, e) {
    if (this.reset(), this._ident = t, this._active = this._handlers[t] || Yi, !this._active.length) this._handlerFb(this._ident, "HOOK", e);
    else for (let i = this._active.length - 1; i >= 0; i--) this._active[i].hook(e);
  }
  put(t, e, i) {
    if (!this._active.length) this._handlerFb(this._ident, "PUT", It(t, e, i));
    else for (let r = this._active.length - 1; r >= 0; r--) this._active[r].put(t, e, i);
  }
  unhook(t, e = true) {
    if (!this._active.length) this._handlerFb(this._ident, "UNHOOK", t);
    else {
      let i = false, r = this._active.length - 1, n = false;
      if (this._stack.paused && (r = this._stack.loopPosition - 1, i = e, n = this._stack.fallThrough, this._stack.paused = false), !n && i === false) {
        for (; r >= 0 && (i = this._active[r].unhook(t), i !== true); r--) if (i instanceof Promise) return this._stack.paused = true, this._stack.loopPosition = r, this._stack.fallThrough = false, i;
        r--;
      }
      for (; r >= 0; r--) if (i = this._active[r].unhook(false), i instanceof Promise) return this._stack.paused = true, this._stack.loopPosition = r, this._stack.fallThrough = true, i;
    }
    this._active = Yi, this._ident = 0;
  }
};
var ji = new ci();
ji.addParam(0);
var Xi = class {
  constructor(t) {
    this._handler = t;
    this._data = "";
    this._params = ji;
    this._hitLimit = false;
  }
  hook(t) {
    this._params = t.length > 1 || t.params[0] ? t.clone() : ji, this._data = "", this._hitLimit = false;
  }
  put(t, e, i) {
    this._hitLimit || (this._data += It(t, e, i), this._data.length > 1e7 && (this._data = "", this._hitLimit = true));
  }
  unhook(t) {
    let e = false;
    if (this._hitLimit) e = false;
    else if (t && (e = this._handler(this._data, this._params), e instanceof Promise)) return e.then((i) => (this._params = ji, this._data = "", this._hitLimit = false, i));
    return this._params = ji, this._data = "", this._hitLimit = false, e;
  }
};
var Fs = class {
  constructor(t) {
    this.table = new Uint8Array(t);
  }
  setDefault(t, e) {
    this.table.fill(t << 4 | e);
  }
  add(t, e, i, r) {
    this.table[e << 8 | t] = i << 4 | r;
  }
  addMany(t, e, i, r) {
    for (let n = 0; n < t.length; n++) this.table[e << 8 | t[n]] = i << 4 | r;
  }
};
var ke = 160;
var hc = (function() {
  let s15 = new Fs(4095), e = Array.apply(null, Array(256)).map((a, u) => u), i = (a, u) => e.slice(a, u), r = i(32, 127), n = i(0, 24);
  n.push(25), n.push.apply(n, i(28, 32));
  let o2 = i(0, 14), l;
  s15.setDefault(1, 0), s15.addMany(r, 0, 2, 0);
  for (l in o2) s15.addMany([24, 26, 153, 154], l, 3, 0), s15.addMany(i(128, 144), l, 3, 0), s15.addMany(i(144, 152), l, 3, 0), s15.add(156, l, 0, 0), s15.add(27, l, 11, 1), s15.add(157, l, 4, 8), s15.addMany([152, 158, 159], l, 0, 7), s15.add(155, l, 11, 3), s15.add(144, l, 11, 9);
  return s15.addMany(n, 0, 3, 0), s15.addMany(n, 1, 3, 1), s15.add(127, 1, 0, 1), s15.addMany(n, 8, 0, 8), s15.addMany(n, 3, 3, 3), s15.add(127, 3, 0, 3), s15.addMany(n, 4, 3, 4), s15.add(127, 4, 0, 4), s15.addMany(n, 6, 3, 6), s15.addMany(n, 5, 3, 5), s15.add(127, 5, 0, 5), s15.addMany(n, 2, 3, 2), s15.add(127, 2, 0, 2), s15.add(93, 1, 4, 8), s15.addMany(r, 8, 5, 8), s15.add(127, 8, 5, 8), s15.addMany([156, 27, 24, 26, 7], 8, 6, 0), s15.addMany(i(28, 32), 8, 0, 8), s15.addMany([88, 94, 95], 1, 0, 7), s15.addMany(r, 7, 0, 7), s15.addMany(n, 7, 0, 7), s15.add(156, 7, 0, 0), s15.add(127, 7, 0, 7), s15.add(91, 1, 11, 3), s15.addMany(i(64, 127), 3, 7, 0), s15.addMany(i(48, 60), 3, 8, 4), s15.addMany([60, 61, 62, 63], 3, 9, 4), s15.addMany(i(48, 60), 4, 8, 4), s15.addMany(i(64, 127), 4, 7, 0), s15.addMany([60, 61, 62, 63], 4, 0, 6), s15.addMany(i(32, 64), 6, 0, 6), s15.add(127, 6, 0, 6), s15.addMany(i(64, 127), 6, 0, 0), s15.addMany(i(32, 48), 3, 9, 5), s15.addMany(i(32, 48), 5, 9, 5), s15.addMany(i(48, 64), 5, 0, 6), s15.addMany(i(64, 127), 5, 7, 0), s15.addMany(i(32, 48), 4, 9, 5), s15.addMany(i(32, 48), 1, 9, 2), s15.addMany(i(32, 48), 2, 9, 2), s15.addMany(i(48, 127), 2, 10, 0), s15.addMany(i(48, 80), 1, 10, 0), s15.addMany(i(81, 88), 1, 10, 0), s15.addMany([89, 90, 92], 1, 10, 0), s15.addMany(i(96, 127), 1, 10, 0), s15.add(80, 1, 11, 9), s15.addMany(n, 9, 0, 9), s15.add(127, 9, 0, 9), s15.addMany(i(28, 32), 9, 0, 9), s15.addMany(i(32, 48), 9, 9, 12), s15.addMany(i(48, 60), 9, 8, 10), s15.addMany([60, 61, 62, 63], 9, 9, 10), s15.addMany(n, 11, 0, 11), s15.addMany(i(32, 128), 11, 0, 11), s15.addMany(i(28, 32), 11, 0, 11), s15.addMany(n, 10, 0, 10), s15.add(127, 10, 0, 10), s15.addMany(i(28, 32), 10, 0, 10), s15.addMany(i(48, 60), 10, 8, 10), s15.addMany([60, 61, 62, 63], 10, 0, 11), s15.addMany(i(32, 48), 10, 9, 12), s15.addMany(n, 12, 0, 12), s15.add(127, 12, 0, 12), s15.addMany(i(28, 32), 12, 0, 12), s15.addMany(i(32, 48), 12, 9, 12), s15.addMany(i(48, 64), 12, 0, 11), s15.addMany(i(64, 127), 12, 12, 13), s15.addMany(i(64, 127), 10, 12, 13), s15.addMany(i(64, 127), 9, 12, 13), s15.addMany(n, 13, 13, 13), s15.addMany(r, 13, 13, 13), s15.add(127, 13, 0, 13), s15.addMany([27, 156, 24, 26], 13, 14, 0), s15.add(ke, 0, 2, 0), s15.add(ke, 8, 5, 8), s15.add(ke, 6, 0, 6), s15.add(ke, 11, 0, 11), s15.add(ke, 13, 13, 13), s15;
})();
var bn = class extends D {
  constructor(e = hc) {
    super();
    this._transitions = e;
    this._parseStack = { state: 0, handlers: [], handlerPos: 0, transition: 0, chunkPos: 0 };
    this.initialState = 0, this.currentState = this.initialState, this._params = new ci(), this._params.addParam(0), this._collect = 0, this.precedingJoinState = 0, this._printHandlerFb = (i, r, n) => {
    }, this._executeHandlerFb = (i) => {
    }, this._csiHandlerFb = (i, r) => {
    }, this._escHandlerFb = (i) => {
    }, this._errorHandlerFb = (i) => i, this._printHandler = this._printHandlerFb, this._executeHandlers = /* @__PURE__ */ Object.create(null), this._csiHandlers = /* @__PURE__ */ Object.create(null), this._escHandlers = /* @__PURE__ */ Object.create(null), this._register(C(() => {
      this._csiHandlers = /* @__PURE__ */ Object.create(null), this._executeHandlers = /* @__PURE__ */ Object.create(null), this._escHandlers = /* @__PURE__ */ Object.create(null);
    })), this._oscParser = this._register(new mn()), this._dcsParser = this._register(new _n()), this._errorHandler = this._errorHandlerFb, this.registerEscHandler({ final: "\\" }, () => true);
  }
  _identifier(e, i = [64, 126]) {
    let r = 0;
    if (e.prefix) {
      if (e.prefix.length > 1) throw new Error("only one byte as prefix supported");
      if (r = e.prefix.charCodeAt(0), r && 60 > r || r > 63) throw new Error("prefix must be in range 0x3c .. 0x3f");
    }
    if (e.intermediates) {
      if (e.intermediates.length > 2) throw new Error("only two bytes as intermediates are supported");
      for (let o2 = 0; o2 < e.intermediates.length; ++o2) {
        let l = e.intermediates.charCodeAt(o2);
        if (32 > l || l > 47) throw new Error("intermediate must be in range 0x20 .. 0x2f");
        r <<= 8, r |= l;
      }
    }
    if (e.final.length !== 1) throw new Error("final must be a single byte");
    let n = e.final.charCodeAt(0);
    if (i[0] > n || n > i[1]) throw new Error(`final must be in range ${i[0]} .. ${i[1]}`);
    return r <<= 8, r |= n, r;
  }
  identToString(e) {
    let i = [];
    for (; e; ) i.push(String.fromCharCode(e & 255)), e >>= 8;
    return i.reverse().join("");
  }
  setPrintHandler(e) {
    this._printHandler = e;
  }
  clearPrintHandler() {
    this._printHandler = this._printHandlerFb;
  }
  registerEscHandler(e, i) {
    let r = this._identifier(e, [48, 126]);
    this._escHandlers[r] === void 0 && (this._escHandlers[r] = []);
    let n = this._escHandlers[r];
    return n.push(i), { dispose: () => {
      let o2 = n.indexOf(i);
      o2 !== -1 && n.splice(o2, 1);
    } };
  }
  clearEscHandler(e) {
    this._escHandlers[this._identifier(e, [48, 126])] && delete this._escHandlers[this._identifier(e, [48, 126])];
  }
  setEscHandlerFallback(e) {
    this._escHandlerFb = e;
  }
  setExecuteHandler(e, i) {
    this._executeHandlers[e.charCodeAt(0)] = i;
  }
  clearExecuteHandler(e) {
    this._executeHandlers[e.charCodeAt(0)] && delete this._executeHandlers[e.charCodeAt(0)];
  }
  setExecuteHandlerFallback(e) {
    this._executeHandlerFb = e;
  }
  registerCsiHandler(e, i) {
    let r = this._identifier(e);
    this._csiHandlers[r] === void 0 && (this._csiHandlers[r] = []);
    let n = this._csiHandlers[r];
    return n.push(i), { dispose: () => {
      let o2 = n.indexOf(i);
      o2 !== -1 && n.splice(o2, 1);
    } };
  }
  clearCsiHandler(e) {
    this._csiHandlers[this._identifier(e)] && delete this._csiHandlers[this._identifier(e)];
  }
  setCsiHandlerFallback(e) {
    this._csiHandlerFb = e;
  }
  registerDcsHandler(e, i) {
    return this._dcsParser.registerHandler(this._identifier(e), i);
  }
  clearDcsHandler(e) {
    this._dcsParser.clearHandler(this._identifier(e));
  }
  setDcsHandlerFallback(e) {
    this._dcsParser.setHandlerFallback(e);
  }
  registerOscHandler(e, i) {
    return this._oscParser.registerHandler(e, i);
  }
  clearOscHandler(e) {
    this._oscParser.clearHandler(e);
  }
  setOscHandlerFallback(e) {
    this._oscParser.setHandlerFallback(e);
  }
  setErrorHandler(e) {
    this._errorHandler = e;
  }
  clearErrorHandler() {
    this._errorHandler = this._errorHandlerFb;
  }
  reset() {
    this.currentState = this.initialState, this._oscParser.reset(), this._dcsParser.reset(), this._params.reset(), this._params.addParam(0), this._collect = 0, this.precedingJoinState = 0, this._parseStack.state !== 0 && (this._parseStack.state = 2, this._parseStack.handlers = []);
  }
  _preserveStack(e, i, r, n, o2) {
    this._parseStack.state = e, this._parseStack.handlers = i, this._parseStack.handlerPos = r, this._parseStack.transition = n, this._parseStack.chunkPos = o2;
  }
  parse(e, i, r) {
    let n = 0, o2 = 0, l = 0, a;
    if (this._parseStack.state) if (this._parseStack.state === 2) this._parseStack.state = 0, l = this._parseStack.chunkPos + 1;
    else {
      if (r === void 0 || this._parseStack.state === 1) throw this._parseStack.state = 1, new Error("improper continuation due to previous async handler, giving up parsing");
      let u = this._parseStack.handlers, h2 = this._parseStack.handlerPos - 1;
      switch (this._parseStack.state) {
        case 3:
          if (r === false && h2 > -1) {
            for (; h2 >= 0 && (a = u[h2](this._params), a !== true); h2--) if (a instanceof Promise) return this._parseStack.handlerPos = h2, a;
          }
          this._parseStack.handlers = [];
          break;
        case 4:
          if (r === false && h2 > -1) {
            for (; h2 >= 0 && (a = u[h2](), a !== true); h2--) if (a instanceof Promise) return this._parseStack.handlerPos = h2, a;
          }
          this._parseStack.handlers = [];
          break;
        case 6:
          if (n = e[this._parseStack.chunkPos], a = this._dcsParser.unhook(n !== 24 && n !== 26, r), a) return a;
          n === 27 && (this._parseStack.transition |= 1), this._params.reset(), this._params.addParam(0), this._collect = 0;
          break;
        case 5:
          if (n = e[this._parseStack.chunkPos], a = this._oscParser.end(n !== 24 && n !== 26, r), a) return a;
          n === 27 && (this._parseStack.transition |= 1), this._params.reset(), this._params.addParam(0), this._collect = 0;
          break;
      }
      this._parseStack.state = 0, l = this._parseStack.chunkPos + 1, this.precedingJoinState = 0, this.currentState = this._parseStack.transition & 15;
    }
    for (let u = l; u < i; ++u) {
      switch (n = e[u], o2 = this._transitions.table[this.currentState << 8 | (n < 160 ? n : ke)], o2 >> 4) {
        case 2:
          for (let m = u + 1; ; ++m) {
            if (m >= i || (n = e[m]) < 32 || n > 126 && n < ke) {
              this._printHandler(e, u, m), u = m - 1;
              break;
            }
            if (++m >= i || (n = e[m]) < 32 || n > 126 && n < ke) {
              this._printHandler(e, u, m), u = m - 1;
              break;
            }
            if (++m >= i || (n = e[m]) < 32 || n > 126 && n < ke) {
              this._printHandler(e, u, m), u = m - 1;
              break;
            }
            if (++m >= i || (n = e[m]) < 32 || n > 126 && n < ke) {
              this._printHandler(e, u, m), u = m - 1;
              break;
            }
          }
          break;
        case 3:
          this._executeHandlers[n] ? this._executeHandlers[n]() : this._executeHandlerFb(n), this.precedingJoinState = 0;
          break;
        case 0:
          break;
        case 1:
          if (this._errorHandler({ position: u, code: n, currentState: this.currentState, collect: this._collect, params: this._params, abort: false }).abort) return;
          break;
        case 7:
          let c = this._csiHandlers[this._collect << 8 | n], d = c ? c.length - 1 : -1;
          for (; d >= 0 && (a = c[d](this._params), a !== true); d--) if (a instanceof Promise) return this._preserveStack(3, c, d, o2, u), a;
          d < 0 && this._csiHandlerFb(this._collect << 8 | n, this._params), this.precedingJoinState = 0;
          break;
        case 8:
          do
            switch (n) {
              case 59:
                this._params.addParam(0);
                break;
              case 58:
                this._params.addSubParam(-1);
                break;
              default:
                this._params.addDigit(n - 48);
            }
          while (++u < i && (n = e[u]) > 47 && n < 60);
          u--;
          break;
        case 9:
          this._collect <<= 8, this._collect |= n;
          break;
        case 10:
          let _2 = this._escHandlers[this._collect << 8 | n], p = _2 ? _2.length - 1 : -1;
          for (; p >= 0 && (a = _2[p](), a !== true); p--) if (a instanceof Promise) return this._preserveStack(4, _2, p, o2, u), a;
          p < 0 && this._escHandlerFb(this._collect << 8 | n), this.precedingJoinState = 0;
          break;
        case 11:
          this._params.reset(), this._params.addParam(0), this._collect = 0;
          break;
        case 12:
          this._dcsParser.hook(this._collect << 8 | n, this._params);
          break;
        case 13:
          for (let m = u + 1; ; ++m) if (m >= i || (n = e[m]) === 24 || n === 26 || n === 27 || n > 127 && n < ke) {
            this._dcsParser.put(e, u, m), u = m - 1;
            break;
          }
          break;
        case 14:
          if (a = this._dcsParser.unhook(n !== 24 && n !== 26), a) return this._preserveStack(6, [], 0, o2, u), a;
          n === 27 && (o2 |= 1), this._params.reset(), this._params.addParam(0), this._collect = 0, this.precedingJoinState = 0;
          break;
        case 4:
          this._oscParser.start();
          break;
        case 5:
          for (let m = u + 1; ; m++) if (m >= i || (n = e[m]) < 32 || n > 127 && n < ke) {
            this._oscParser.put(e, u, m), u = m - 1;
            break;
          }
          break;
        case 6:
          if (a = this._oscParser.end(n !== 24 && n !== 26), a) return this._preserveStack(5, [], 0, o2, u), a;
          n === 27 && (o2 |= 1), this._params.reset(), this._params.addParam(0), this._collect = 0, this.precedingJoinState = 0;
          break;
      }
      this.currentState = o2 & 15;
    }
  }
};
var dc = /^([\da-f])\/([\da-f])\/([\da-f])$|^([\da-f]{2})\/([\da-f]{2})\/([\da-f]{2})$|^([\da-f]{3})\/([\da-f]{3})\/([\da-f]{3})$|^([\da-f]{4})\/([\da-f]{4})\/([\da-f]{4})$/;
var fc = /^[\da-f]+$/;
function Ws(s15) {
  if (!s15) return;
  let t = s15.toLowerCase();
  if (t.indexOf("rgb:") === 0) {
    t = t.slice(4);
    let e = dc.exec(t);
    if (e) {
      let i = e[1] ? 15 : e[4] ? 255 : e[7] ? 4095 : 65535;
      return [Math.round(parseInt(e[1] || e[4] || e[7] || e[10], 16) / i * 255), Math.round(parseInt(e[2] || e[5] || e[8] || e[11], 16) / i * 255), Math.round(parseInt(e[3] || e[6] || e[9] || e[12], 16) / i * 255)];
    }
  } else if (t.indexOf("#") === 0 && (t = t.slice(1), fc.exec(t) && [3, 6, 9, 12].includes(t.length))) {
    let e = t.length / 3, i = [0, 0, 0];
    for (let r = 0; r < 3; ++r) {
      let n = parseInt(t.slice(e * r, e * r + e), 16);
      i[r] = e === 1 ? n << 4 : e === 2 ? n : e === 3 ? n >> 4 : n >> 8;
    }
    return i;
  }
}
function Hs(s15, t) {
  let e = s15.toString(16), i = e.length < 2 ? "0" + e : e;
  switch (t) {
    case 4:
      return e[0];
    case 8:
      return i;
    case 12:
      return (i + i).slice(0, 3);
    default:
      return i + i;
  }
}
function ml(s15, t = 16) {
  let [e, i, r] = s15;
  return `rgb:${Hs(e, t)}/${Hs(i, t)}/${Hs(r, t)}`;
}
var mc = { "(": 0, ")": 1, "*": 2, "+": 3, "-": 1, ".": 2 };
var ut = 131072;
var _l = 10;
function bl(s15, t) {
  if (s15 > 24) return t.setWinLines || false;
  switch (s15) {
    case 1:
      return !!t.restoreWin;
    case 2:
      return !!t.minimizeWin;
    case 3:
      return !!t.setWinPosition;
    case 4:
      return !!t.setWinSizePixels;
    case 5:
      return !!t.raiseWin;
    case 6:
      return !!t.lowerWin;
    case 7:
      return !!t.refreshWin;
    case 8:
      return !!t.setWinSizeChars;
    case 9:
      return !!t.maximizeWin;
    case 10:
      return !!t.fullscreenWin;
    case 11:
      return !!t.getWinState;
    case 13:
      return !!t.getWinPosition;
    case 14:
      return !!t.getWinSizePixels;
    case 15:
      return !!t.getScreenSizePixels;
    case 16:
      return !!t.getCellSizePixels;
    case 18:
      return !!t.getWinSizeChars;
    case 19:
      return !!t.getScreenSizeChars;
    case 20:
      return !!t.getIconTitle;
    case 21:
      return !!t.getWinTitle;
    case 22:
      return !!t.pushTitle;
    case 23:
      return !!t.popTitle;
    case 24:
      return !!t.setWinLines;
  }
  return false;
}
var vl = 5e3;
var gl = 0;
var vn = class extends D {
  constructor(e, i, r, n, o2, l, a, u, h2 = new bn()) {
    super();
    this._bufferService = e;
    this._charsetService = i;
    this._coreService = r;
    this._logService = n;
    this._optionsService = o2;
    this._oscLinkService = l;
    this._coreMouseService = a;
    this._unicodeService = u;
    this._parser = h2;
    this._parseBuffer = new Uint32Array(4096);
    this._stringDecoder = new er();
    this._utf8Decoder = new tr();
    this._windowTitle = "";
    this._iconName = "";
    this._windowTitleStack = [];
    this._iconNameStack = [];
    this._curAttrData = X2.clone();
    this._eraseAttrDataInternal = X2.clone();
    this._onRequestBell = this._register(new v());
    this.onRequestBell = this._onRequestBell.event;
    this._onRequestRefreshRows = this._register(new v());
    this.onRequestRefreshRows = this._onRequestRefreshRows.event;
    this._onRequestReset = this._register(new v());
    this.onRequestReset = this._onRequestReset.event;
    this._onRequestSendFocus = this._register(new v());
    this.onRequestSendFocus = this._onRequestSendFocus.event;
    this._onRequestSyncScrollBar = this._register(new v());
    this.onRequestSyncScrollBar = this._onRequestSyncScrollBar.event;
    this._onRequestWindowsOptionsReport = this._register(new v());
    this.onRequestWindowsOptionsReport = this._onRequestWindowsOptionsReport.event;
    this._onA11yChar = this._register(new v());
    this.onA11yChar = this._onA11yChar.event;
    this._onA11yTab = this._register(new v());
    this.onA11yTab = this._onA11yTab.event;
    this._onCursorMove = this._register(new v());
    this.onCursorMove = this._onCursorMove.event;
    this._onLineFeed = this._register(new v());
    this.onLineFeed = this._onLineFeed.event;
    this._onScroll = this._register(new v());
    this.onScroll = this._onScroll.event;
    this._onTitleChange = this._register(new v());
    this.onTitleChange = this._onTitleChange.event;
    this._onColor = this._register(new v());
    this.onColor = this._onColor.event;
    this._parseStack = { paused: false, cursorStartX: 0, cursorStartY: 0, decodedLength: 0, position: 0 };
    this._specialColors = [256, 257, 258];
    this._register(this._parser), this._dirtyRowTracker = new Zi(this._bufferService), this._activeBuffer = this._bufferService.buffer, this._register(this._bufferService.buffers.onBufferActivate((c) => this._activeBuffer = c.activeBuffer)), this._parser.setCsiHandlerFallback((c, d) => {
      this._logService.debug("Unknown CSI code: ", { identifier: this._parser.identToString(c), params: d.toArray() });
    }), this._parser.setEscHandlerFallback((c) => {
      this._logService.debug("Unknown ESC code: ", { identifier: this._parser.identToString(c) });
    }), this._parser.setExecuteHandlerFallback((c) => {
      this._logService.debug("Unknown EXECUTE code: ", { code: c });
    }), this._parser.setOscHandlerFallback((c, d, _2) => {
      this._logService.debug("Unknown OSC code: ", { identifier: c, action: d, data: _2 });
    }), this._parser.setDcsHandlerFallback((c, d, _2) => {
      d === "HOOK" && (_2 = _2.toArray()), this._logService.debug("Unknown DCS code: ", { identifier: this._parser.identToString(c), action: d, payload: _2 });
    }), this._parser.setPrintHandler((c, d, _2) => this.print(c, d, _2)), this._parser.registerCsiHandler({ final: "@" }, (c) => this.insertChars(c)), this._parser.registerCsiHandler({ intermediates: " ", final: "@" }, (c) => this.scrollLeft(c)), this._parser.registerCsiHandler({ final: "A" }, (c) => this.cursorUp(c)), this._parser.registerCsiHandler({ intermediates: " ", final: "A" }, (c) => this.scrollRight(c)), this._parser.registerCsiHandler({ final: "B" }, (c) => this.cursorDown(c)), this._parser.registerCsiHandler({ final: "C" }, (c) => this.cursorForward(c)), this._parser.registerCsiHandler({ final: "D" }, (c) => this.cursorBackward(c)), this._parser.registerCsiHandler({ final: "E" }, (c) => this.cursorNextLine(c)), this._parser.registerCsiHandler({ final: "F" }, (c) => this.cursorPrecedingLine(c)), this._parser.registerCsiHandler({ final: "G" }, (c) => this.cursorCharAbsolute(c)), this._parser.registerCsiHandler({ final: "H" }, (c) => this.cursorPosition(c)), this._parser.registerCsiHandler({ final: "I" }, (c) => this.cursorForwardTab(c)), this._parser.registerCsiHandler({ final: "J" }, (c) => this.eraseInDisplay(c, false)), this._parser.registerCsiHandler({ prefix: "?", final: "J" }, (c) => this.eraseInDisplay(c, true)), this._parser.registerCsiHandler({ final: "K" }, (c) => this.eraseInLine(c, false)), this._parser.registerCsiHandler({ prefix: "?", final: "K" }, (c) => this.eraseInLine(c, true)), this._parser.registerCsiHandler({ final: "L" }, (c) => this.insertLines(c)), this._parser.registerCsiHandler({ final: "M" }, (c) => this.deleteLines(c)), this._parser.registerCsiHandler({ final: "P" }, (c) => this.deleteChars(c)), this._parser.registerCsiHandler({ final: "S" }, (c) => this.scrollUp(c)), this._parser.registerCsiHandler({ final: "T" }, (c) => this.scrollDown(c)), this._parser.registerCsiHandler({ final: "X" }, (c) => this.eraseChars(c)), this._parser.registerCsiHandler({ final: "Z" }, (c) => this.cursorBackwardTab(c)), this._parser.registerCsiHandler({ final: "`" }, (c) => this.charPosAbsolute(c)), this._parser.registerCsiHandler({ final: "a" }, (c) => this.hPositionRelative(c)), this._parser.registerCsiHandler({ final: "b" }, (c) => this.repeatPrecedingCharacter(c)), this._parser.registerCsiHandler({ final: "c" }, (c) => this.sendDeviceAttributesPrimary(c)), this._parser.registerCsiHandler({ prefix: ">", final: "c" }, (c) => this.sendDeviceAttributesSecondary(c)), this._parser.registerCsiHandler({ final: "d" }, (c) => this.linePosAbsolute(c)), this._parser.registerCsiHandler({ final: "e" }, (c) => this.vPositionRelative(c)), this._parser.registerCsiHandler({ final: "f" }, (c) => this.hVPosition(c)), this._parser.registerCsiHandler({ final: "g" }, (c) => this.tabClear(c)), this._parser.registerCsiHandler({ final: "h" }, (c) => this.setMode(c)), this._parser.registerCsiHandler({ prefix: "?", final: "h" }, (c) => this.setModePrivate(c)), this._parser.registerCsiHandler({ final: "l" }, (c) => this.resetMode(c)), this._parser.registerCsiHandler({ prefix: "?", final: "l" }, (c) => this.resetModePrivate(c)), this._parser.registerCsiHandler({ final: "m" }, (c) => this.charAttributes(c)), this._parser.registerCsiHandler({ final: "n" }, (c) => this.deviceStatus(c)), this._parser.registerCsiHandler({ prefix: "?", final: "n" }, (c) => this.deviceStatusPrivate(c)), this._parser.registerCsiHandler({ intermediates: "!", final: "p" }, (c) => this.softReset(c)), this._parser.registerCsiHandler({ intermediates: " ", final: "q" }, (c) => this.setCursorStyle(c)), this._parser.registerCsiHandler({ final: "r" }, (c) => this.setScrollRegion(c)), this._parser.registerCsiHandler({ final: "s" }, (c) => this.saveCursor(c)), this._parser.registerCsiHandler({ final: "t" }, (c) => this.windowOptions(c)), this._parser.registerCsiHandler({ final: "u" }, (c) => this.restoreCursor(c)), this._parser.registerCsiHandler({ intermediates: "'", final: "}" }, (c) => this.insertColumns(c)), this._parser.registerCsiHandler({ intermediates: "'", final: "~" }, (c) => this.deleteColumns(c)), this._parser.registerCsiHandler({ intermediates: '"', final: "q" }, (c) => this.selectProtected(c)), this._parser.registerCsiHandler({ intermediates: "$", final: "p" }, (c) => this.requestMode(c, true)), this._parser.registerCsiHandler({ prefix: "?", intermediates: "$", final: "p" }, (c) => this.requestMode(c, false)), this._parser.setExecuteHandler(b.BEL, () => this.bell()), this._parser.setExecuteHandler(b.LF, () => this.lineFeed()), this._parser.setExecuteHandler(b.VT, () => this.lineFeed()), this._parser.setExecuteHandler(b.FF, () => this.lineFeed()), this._parser.setExecuteHandler(b.CR, () => this.carriageReturn()), this._parser.setExecuteHandler(b.BS, () => this.backspace()), this._parser.setExecuteHandler(b.HT, () => this.tab()), this._parser.setExecuteHandler(b.SO, () => this.shiftOut()), this._parser.setExecuteHandler(b.SI, () => this.shiftIn()), this._parser.setExecuteHandler(Ai.IND, () => this.index()), this._parser.setExecuteHandler(Ai.NEL, () => this.nextLine()), this._parser.setExecuteHandler(Ai.HTS, () => this.tabSet()), this._parser.registerOscHandler(0, new pe((c) => (this.setTitle(c), this.setIconName(c), true))), this._parser.registerOscHandler(1, new pe((c) => this.setIconName(c))), this._parser.registerOscHandler(2, new pe((c) => this.setTitle(c))), this._parser.registerOscHandler(4, new pe((c) => this.setOrReportIndexedColor(c))), this._parser.registerOscHandler(8, new pe((c) => this.setHyperlink(c))), this._parser.registerOscHandler(10, new pe((c) => this.setOrReportFgColor(c))), this._parser.registerOscHandler(11, new pe((c) => this.setOrReportBgColor(c))), this._parser.registerOscHandler(12, new pe((c) => this.setOrReportCursorColor(c))), this._parser.registerOscHandler(104, new pe((c) => this.restoreIndexedColor(c))), this._parser.registerOscHandler(110, new pe((c) => this.restoreFgColor(c))), this._parser.registerOscHandler(111, new pe((c) => this.restoreBgColor(c))), this._parser.registerOscHandler(112, new pe((c) => this.restoreCursorColor(c))), this._parser.registerEscHandler({ final: "7" }, () => this.saveCursor()), this._parser.registerEscHandler({ final: "8" }, () => this.restoreCursor()), this._parser.registerEscHandler({ final: "D" }, () => this.index()), this._parser.registerEscHandler({ final: "E" }, () => this.nextLine()), this._parser.registerEscHandler({ final: "H" }, () => this.tabSet()), this._parser.registerEscHandler({ final: "M" }, () => this.reverseIndex()), this._parser.registerEscHandler({ final: "=" }, () => this.keypadApplicationMode()), this._parser.registerEscHandler({ final: ">" }, () => this.keypadNumericMode()), this._parser.registerEscHandler({ final: "c" }, () => this.fullReset()), this._parser.registerEscHandler({ final: "n" }, () => this.setgLevel(2)), this._parser.registerEscHandler({ final: "o" }, () => this.setgLevel(3)), this._parser.registerEscHandler({ final: "|" }, () => this.setgLevel(3)), this._parser.registerEscHandler({ final: "}" }, () => this.setgLevel(2)), this._parser.registerEscHandler({ final: "~" }, () => this.setgLevel(1)), this._parser.registerEscHandler({ intermediates: "%", final: "@" }, () => this.selectDefaultCharset()), this._parser.registerEscHandler({ intermediates: "%", final: "G" }, () => this.selectDefaultCharset());
    for (let c in ne) this._parser.registerEscHandler({ intermediates: "(", final: c }, () => this.selectCharset("(" + c)), this._parser.registerEscHandler({ intermediates: ")", final: c }, () => this.selectCharset(")" + c)), this._parser.registerEscHandler({ intermediates: "*", final: c }, () => this.selectCharset("*" + c)), this._parser.registerEscHandler({ intermediates: "+", final: c }, () => this.selectCharset("+" + c)), this._parser.registerEscHandler({ intermediates: "-", final: c }, () => this.selectCharset("-" + c)), this._parser.registerEscHandler({ intermediates: ".", final: c }, () => this.selectCharset("." + c)), this._parser.registerEscHandler({ intermediates: "/", final: c }, () => this.selectCharset("/" + c));
    this._parser.registerEscHandler({ intermediates: "#", final: "8" }, () => this.screenAlignmentPattern()), this._parser.setErrorHandler((c) => (this._logService.error("Parsing error: ", c), c)), this._parser.registerDcsHandler({ intermediates: "$", final: "q" }, new Xi((c, d) => this.requestStatusString(c, d)));
  }
  getAttrData() {
    return this._curAttrData;
  }
  _preserveStack(e, i, r, n) {
    this._parseStack.paused = true, this._parseStack.cursorStartX = e, this._parseStack.cursorStartY = i, this._parseStack.decodedLength = r, this._parseStack.position = n;
  }
  _logSlowResolvingAsync(e) {
    this._logService.logLevel <= 3 && Promise.race([e, new Promise((i, r) => setTimeout(() => r("#SLOW_TIMEOUT"), vl))]).catch((i) => {
      if (i !== "#SLOW_TIMEOUT") throw i;
      console.warn(`async parser handler taking longer than ${vl} ms`);
    });
  }
  _getCurrentLinkId() {
    return this._curAttrData.extended.urlId;
  }
  parse(e, i) {
    let r, n = this._activeBuffer.x, o2 = this._activeBuffer.y, l = 0, a = this._parseStack.paused;
    if (a) {
      if (r = this._parser.parse(this._parseBuffer, this._parseStack.decodedLength, i)) return this._logSlowResolvingAsync(r), r;
      n = this._parseStack.cursorStartX, o2 = this._parseStack.cursorStartY, this._parseStack.paused = false, e.length > ut && (l = this._parseStack.position + ut);
    }
    if (this._logService.logLevel <= 1 && this._logService.debug(`parsing data ${typeof e == "string" ? ` "${e}"` : ` "${Array.prototype.map.call(e, (c) => String.fromCharCode(c)).join("")}"`}`), this._logService.logLevel === 0 && this._logService.trace("parsing data (codes)", typeof e == "string" ? e.split("").map((c) => c.charCodeAt(0)) : e), this._parseBuffer.length < e.length && this._parseBuffer.length < ut && (this._parseBuffer = new Uint32Array(Math.min(e.length, ut))), a || this._dirtyRowTracker.clearRange(), e.length > ut) for (let c = l; c < e.length; c += ut) {
      let d = c + ut < e.length ? c + ut : e.length, _2 = typeof e == "string" ? this._stringDecoder.decode(e.substring(c, d), this._parseBuffer) : this._utf8Decoder.decode(e.subarray(c, d), this._parseBuffer);
      if (r = this._parser.parse(this._parseBuffer, _2)) return this._preserveStack(n, o2, _2, c), this._logSlowResolvingAsync(r), r;
    }
    else if (!a) {
      let c = typeof e == "string" ? this._stringDecoder.decode(e, this._parseBuffer) : this._utf8Decoder.decode(e, this._parseBuffer);
      if (r = this._parser.parse(this._parseBuffer, c)) return this._preserveStack(n, o2, c, 0), this._logSlowResolvingAsync(r), r;
    }
    (this._activeBuffer.x !== n || this._activeBuffer.y !== o2) && this._onCursorMove.fire();
    let u = this._dirtyRowTracker.end + (this._bufferService.buffer.ybase - this._bufferService.buffer.ydisp), h2 = this._dirtyRowTracker.start + (this._bufferService.buffer.ybase - this._bufferService.buffer.ydisp);
    h2 < this._bufferService.rows && this._onRequestRefreshRows.fire({ start: Math.min(h2, this._bufferService.rows - 1), end: Math.min(u, this._bufferService.rows - 1) });
  }
  print(e, i, r) {
    let n, o2, l = this._charsetService.charset, a = this._optionsService.rawOptions.screenReaderMode, u = this._bufferService.cols, h2 = this._coreService.decPrivateModes.wraparound, c = this._coreService.modes.insertMode, d = this._curAttrData, _2 = this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y);
    this._dirtyRowTracker.markDirty(this._activeBuffer.y), this._activeBuffer.x && r - i > 0 && _2.getWidth(this._activeBuffer.x - 1) === 2 && _2.setCellFromCodepoint(this._activeBuffer.x - 1, 0, 1, d);
    let p = this._parser.precedingJoinState;
    for (let m = i; m < r; ++m) {
      if (n = e[m], n < 127 && l) {
        let O = l[String.fromCharCode(n)];
        O && (n = O.charCodeAt(0));
      }
      let f = this._unicodeService.charProperties(n, p);
      o2 = Ae.extractWidth(f);
      let A = Ae.extractShouldJoin(f), R = A ? Ae.extractWidth(p) : 0;
      if (p = f, a && this._onA11yChar.fire(Ce(n)), this._getCurrentLinkId() && this._oscLinkService.addLineToLink(this._getCurrentLinkId(), this._activeBuffer.ybase + this._activeBuffer.y), this._activeBuffer.x + o2 - R > u) {
        if (h2) {
          let O = _2, I = this._activeBuffer.x - R;
          for (this._activeBuffer.x = R, this._activeBuffer.y++, this._activeBuffer.y === this._activeBuffer.scrollBottom + 1 ? (this._activeBuffer.y--, this._bufferService.scroll(this._eraseAttrData(), true)) : (this._activeBuffer.y >= this._bufferService.rows && (this._activeBuffer.y = this._bufferService.rows - 1), this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y).isWrapped = true), _2 = this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y), R > 0 && _2 instanceof Ze && _2.copyCellsFrom(O, I, 0, R, false); I < u; ) O.setCellFromCodepoint(I++, 0, 1, d);
        } else if (this._activeBuffer.x = u - 1, o2 === 2) continue;
      }
      if (A && this._activeBuffer.x) {
        let O = _2.getWidth(this._activeBuffer.x - 1) ? 1 : 2;
        _2.addCodepointToCell(this._activeBuffer.x - O, n, o2);
        for (let I = o2 - R; --I >= 0; ) _2.setCellFromCodepoint(this._activeBuffer.x++, 0, 0, d);
        continue;
      }
      if (c && (_2.insertCells(this._activeBuffer.x, o2 - R, this._activeBuffer.getNullCell(d)), _2.getWidth(u - 1) === 2 && _2.setCellFromCodepoint(u - 1, 0, 1, d)), _2.setCellFromCodepoint(this._activeBuffer.x++, n, o2, d), o2 > 0) for (; --o2; ) _2.setCellFromCodepoint(this._activeBuffer.x++, 0, 0, d);
    }
    this._parser.precedingJoinState = p, this._activeBuffer.x < u && r - i > 0 && _2.getWidth(this._activeBuffer.x) === 0 && !_2.hasContent(this._activeBuffer.x) && _2.setCellFromCodepoint(this._activeBuffer.x, 0, 1, d), this._dirtyRowTracker.markDirty(this._activeBuffer.y);
  }
  registerCsiHandler(e, i) {
    return e.final === "t" && !e.prefix && !e.intermediates ? this._parser.registerCsiHandler(e, (r) => bl(r.params[0], this._optionsService.rawOptions.windowOptions) ? i(r) : true) : this._parser.registerCsiHandler(e, i);
  }
  registerDcsHandler(e, i) {
    return this._parser.registerDcsHandler(e, new Xi(i));
  }
  registerEscHandler(e, i) {
    return this._parser.registerEscHandler(e, i);
  }
  registerOscHandler(e, i) {
    return this._parser.registerOscHandler(e, new pe(i));
  }
  bell() {
    return this._onRequestBell.fire(), true;
  }
  lineFeed() {
    return this._dirtyRowTracker.markDirty(this._activeBuffer.y), this._optionsService.rawOptions.convertEol && (this._activeBuffer.x = 0), this._activeBuffer.y++, this._activeBuffer.y === this._activeBuffer.scrollBottom + 1 ? (this._activeBuffer.y--, this._bufferService.scroll(this._eraseAttrData())) : this._activeBuffer.y >= this._bufferService.rows ? this._activeBuffer.y = this._bufferService.rows - 1 : this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y).isWrapped = false, this._activeBuffer.x >= this._bufferService.cols && this._activeBuffer.x--, this._dirtyRowTracker.markDirty(this._activeBuffer.y), this._onLineFeed.fire(), true;
  }
  carriageReturn() {
    return this._activeBuffer.x = 0, true;
  }
  backspace() {
    if (!this._coreService.decPrivateModes.reverseWraparound) return this._restrictCursor(), this._activeBuffer.x > 0 && this._activeBuffer.x--, true;
    if (this._restrictCursor(this._bufferService.cols), this._activeBuffer.x > 0) this._activeBuffer.x--;
    else if (this._activeBuffer.x === 0 && this._activeBuffer.y > this._activeBuffer.scrollTop && this._activeBuffer.y <= this._activeBuffer.scrollBottom && this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y)?.isWrapped) {
      this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y).isWrapped = false, this._activeBuffer.y--, this._activeBuffer.x = this._bufferService.cols - 1;
      let e = this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y);
      e.hasWidth(this._activeBuffer.x) && !e.hasContent(this._activeBuffer.x) && this._activeBuffer.x--;
    }
    return this._restrictCursor(), true;
  }
  tab() {
    if (this._activeBuffer.x >= this._bufferService.cols) return true;
    let e = this._activeBuffer.x;
    return this._activeBuffer.x = this._activeBuffer.nextStop(), this._optionsService.rawOptions.screenReaderMode && this._onA11yTab.fire(this._activeBuffer.x - e), true;
  }
  shiftOut() {
    return this._charsetService.setgLevel(1), true;
  }
  shiftIn() {
    return this._charsetService.setgLevel(0), true;
  }
  _restrictCursor(e = this._bufferService.cols - 1) {
    this._activeBuffer.x = Math.min(e, Math.max(0, this._activeBuffer.x)), this._activeBuffer.y = this._coreService.decPrivateModes.origin ? Math.min(this._activeBuffer.scrollBottom, Math.max(this._activeBuffer.scrollTop, this._activeBuffer.y)) : Math.min(this._bufferService.rows - 1, Math.max(0, this._activeBuffer.y)), this._dirtyRowTracker.markDirty(this._activeBuffer.y);
  }
  _setCursor(e, i) {
    this._dirtyRowTracker.markDirty(this._activeBuffer.y), this._coreService.decPrivateModes.origin ? (this._activeBuffer.x = e, this._activeBuffer.y = this._activeBuffer.scrollTop + i) : (this._activeBuffer.x = e, this._activeBuffer.y = i), this._restrictCursor(), this._dirtyRowTracker.markDirty(this._activeBuffer.y);
  }
  _moveCursor(e, i) {
    this._restrictCursor(), this._setCursor(this._activeBuffer.x + e, this._activeBuffer.y + i);
  }
  cursorUp(e) {
    let i = this._activeBuffer.y - this._activeBuffer.scrollTop;
    return i >= 0 ? this._moveCursor(0, -Math.min(i, e.params[0] || 1)) : this._moveCursor(0, -(e.params[0] || 1)), true;
  }
  cursorDown(e) {
    let i = this._activeBuffer.scrollBottom - this._activeBuffer.y;
    return i >= 0 ? this._moveCursor(0, Math.min(i, e.params[0] || 1)) : this._moveCursor(0, e.params[0] || 1), true;
  }
  cursorForward(e) {
    return this._moveCursor(e.params[0] || 1, 0), true;
  }
  cursorBackward(e) {
    return this._moveCursor(-(e.params[0] || 1), 0), true;
  }
  cursorNextLine(e) {
    return this.cursorDown(e), this._activeBuffer.x = 0, true;
  }
  cursorPrecedingLine(e) {
    return this.cursorUp(e), this._activeBuffer.x = 0, true;
  }
  cursorCharAbsolute(e) {
    return this._setCursor((e.params[0] || 1) - 1, this._activeBuffer.y), true;
  }
  cursorPosition(e) {
    return this._setCursor(e.length >= 2 ? (e.params[1] || 1) - 1 : 0, (e.params[0] || 1) - 1), true;
  }
  charPosAbsolute(e) {
    return this._setCursor((e.params[0] || 1) - 1, this._activeBuffer.y), true;
  }
  hPositionRelative(e) {
    return this._moveCursor(e.params[0] || 1, 0), true;
  }
  linePosAbsolute(e) {
    return this._setCursor(this._activeBuffer.x, (e.params[0] || 1) - 1), true;
  }
  vPositionRelative(e) {
    return this._moveCursor(0, e.params[0] || 1), true;
  }
  hVPosition(e) {
    return this.cursorPosition(e), true;
  }
  tabClear(e) {
    let i = e.params[0];
    return i === 0 ? delete this._activeBuffer.tabs[this._activeBuffer.x] : i === 3 && (this._activeBuffer.tabs = {}), true;
  }
  cursorForwardTab(e) {
    if (this._activeBuffer.x >= this._bufferService.cols) return true;
    let i = e.params[0] || 1;
    for (; i--; ) this._activeBuffer.x = this._activeBuffer.nextStop();
    return true;
  }
  cursorBackwardTab(e) {
    if (this._activeBuffer.x >= this._bufferService.cols) return true;
    let i = e.params[0] || 1;
    for (; i--; ) this._activeBuffer.x = this._activeBuffer.prevStop();
    return true;
  }
  selectProtected(e) {
    let i = e.params[0];
    return i === 1 && (this._curAttrData.bg |= 536870912), (i === 2 || i === 0) && (this._curAttrData.bg &= -536870913), true;
  }
  _eraseInBufferLine(e, i, r, n = false, o2 = false) {
    let l = this._activeBuffer.lines.get(this._activeBuffer.ybase + e);
    l.replaceCells(i, r, this._activeBuffer.getNullCell(this._eraseAttrData()), o2), n && (l.isWrapped = false);
  }
  _resetBufferLine(e, i = false) {
    let r = this._activeBuffer.lines.get(this._activeBuffer.ybase + e);
    r && (r.fill(this._activeBuffer.getNullCell(this._eraseAttrData()), i), this._bufferService.buffer.clearMarkers(this._activeBuffer.ybase + e), r.isWrapped = false);
  }
  eraseInDisplay(e, i = false) {
    this._restrictCursor(this._bufferService.cols);
    let r;
    switch (e.params[0]) {
      case 0:
        for (r = this._activeBuffer.y, this._dirtyRowTracker.markDirty(r), this._eraseInBufferLine(r++, this._activeBuffer.x, this._bufferService.cols, this._activeBuffer.x === 0, i); r < this._bufferService.rows; r++) this._resetBufferLine(r, i);
        this._dirtyRowTracker.markDirty(r);
        break;
      case 1:
        for (r = this._activeBuffer.y, this._dirtyRowTracker.markDirty(r), this._eraseInBufferLine(r, 0, this._activeBuffer.x + 1, true, i), this._activeBuffer.x + 1 >= this._bufferService.cols && (this._activeBuffer.lines.get(r + 1).isWrapped = false); r--; ) this._resetBufferLine(r, i);
        this._dirtyRowTracker.markDirty(0);
        break;
      case 2:
        if (this._optionsService.rawOptions.scrollOnEraseInDisplay) {
          for (r = this._bufferService.rows, this._dirtyRowTracker.markRangeDirty(0, r - 1); r-- && !this._activeBuffer.lines.get(this._activeBuffer.ybase + r)?.getTrimmedLength(); ) ;
          for (; r >= 0; r--) this._bufferService.scroll(this._eraseAttrData());
        } else {
          for (r = this._bufferService.rows, this._dirtyRowTracker.markDirty(r - 1); r--; ) this._resetBufferLine(r, i);
          this._dirtyRowTracker.markDirty(0);
        }
        break;
      case 3:
        let n = this._activeBuffer.lines.length - this._bufferService.rows;
        n > 0 && (this._activeBuffer.lines.trimStart(n), this._activeBuffer.ybase = Math.max(this._activeBuffer.ybase - n, 0), this._activeBuffer.ydisp = Math.max(this._activeBuffer.ydisp - n, 0), this._onScroll.fire(0));
        break;
    }
    return true;
  }
  eraseInLine(e, i = false) {
    switch (this._restrictCursor(this._bufferService.cols), e.params[0]) {
      case 0:
        this._eraseInBufferLine(this._activeBuffer.y, this._activeBuffer.x, this._bufferService.cols, this._activeBuffer.x === 0, i);
        break;
      case 1:
        this._eraseInBufferLine(this._activeBuffer.y, 0, this._activeBuffer.x + 1, false, i);
        break;
      case 2:
        this._eraseInBufferLine(this._activeBuffer.y, 0, this._bufferService.cols, true, i);
        break;
    }
    return this._dirtyRowTracker.markDirty(this._activeBuffer.y), true;
  }
  insertLines(e) {
    this._restrictCursor();
    let i = e.params[0] || 1;
    if (this._activeBuffer.y > this._activeBuffer.scrollBottom || this._activeBuffer.y < this._activeBuffer.scrollTop) return true;
    let r = this._activeBuffer.ybase + this._activeBuffer.y, n = this._bufferService.rows - 1 - this._activeBuffer.scrollBottom, o2 = this._bufferService.rows - 1 + this._activeBuffer.ybase - n + 1;
    for (; i--; ) this._activeBuffer.lines.splice(o2 - 1, 1), this._activeBuffer.lines.splice(r, 0, this._activeBuffer.getBlankLine(this._eraseAttrData()));
    return this._dirtyRowTracker.markRangeDirty(this._activeBuffer.y, this._activeBuffer.scrollBottom), this._activeBuffer.x = 0, true;
  }
  deleteLines(e) {
    this._restrictCursor();
    let i = e.params[0] || 1;
    if (this._activeBuffer.y > this._activeBuffer.scrollBottom || this._activeBuffer.y < this._activeBuffer.scrollTop) return true;
    let r = this._activeBuffer.ybase + this._activeBuffer.y, n;
    for (n = this._bufferService.rows - 1 - this._activeBuffer.scrollBottom, n = this._bufferService.rows - 1 + this._activeBuffer.ybase - n; i--; ) this._activeBuffer.lines.splice(r, 1), this._activeBuffer.lines.splice(n, 0, this._activeBuffer.getBlankLine(this._eraseAttrData()));
    return this._dirtyRowTracker.markRangeDirty(this._activeBuffer.y, this._activeBuffer.scrollBottom), this._activeBuffer.x = 0, true;
  }
  insertChars(e) {
    this._restrictCursor();
    let i = this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y);
    return i && (i.insertCells(this._activeBuffer.x, e.params[0] || 1, this._activeBuffer.getNullCell(this._eraseAttrData())), this._dirtyRowTracker.markDirty(this._activeBuffer.y)), true;
  }
  deleteChars(e) {
    this._restrictCursor();
    let i = this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y);
    return i && (i.deleteCells(this._activeBuffer.x, e.params[0] || 1, this._activeBuffer.getNullCell(this._eraseAttrData())), this._dirtyRowTracker.markDirty(this._activeBuffer.y)), true;
  }
  scrollUp(e) {
    let i = e.params[0] || 1;
    for (; i--; ) this._activeBuffer.lines.splice(this._activeBuffer.ybase + this._activeBuffer.scrollTop, 1), this._activeBuffer.lines.splice(this._activeBuffer.ybase + this._activeBuffer.scrollBottom, 0, this._activeBuffer.getBlankLine(this._eraseAttrData()));
    return this._dirtyRowTracker.markRangeDirty(this._activeBuffer.scrollTop, this._activeBuffer.scrollBottom), true;
  }
  scrollDown(e) {
    let i = e.params[0] || 1;
    for (; i--; ) this._activeBuffer.lines.splice(this._activeBuffer.ybase + this._activeBuffer.scrollBottom, 1), this._activeBuffer.lines.splice(this._activeBuffer.ybase + this._activeBuffer.scrollTop, 0, this._activeBuffer.getBlankLine(X2));
    return this._dirtyRowTracker.markRangeDirty(this._activeBuffer.scrollTop, this._activeBuffer.scrollBottom), true;
  }
  scrollLeft(e) {
    if (this._activeBuffer.y > this._activeBuffer.scrollBottom || this._activeBuffer.y < this._activeBuffer.scrollTop) return true;
    let i = e.params[0] || 1;
    for (let r = this._activeBuffer.scrollTop; r <= this._activeBuffer.scrollBottom; ++r) {
      let n = this._activeBuffer.lines.get(this._activeBuffer.ybase + r);
      n.deleteCells(0, i, this._activeBuffer.getNullCell(this._eraseAttrData())), n.isWrapped = false;
    }
    return this._dirtyRowTracker.markRangeDirty(this._activeBuffer.scrollTop, this._activeBuffer.scrollBottom), true;
  }
  scrollRight(e) {
    if (this._activeBuffer.y > this._activeBuffer.scrollBottom || this._activeBuffer.y < this._activeBuffer.scrollTop) return true;
    let i = e.params[0] || 1;
    for (let r = this._activeBuffer.scrollTop; r <= this._activeBuffer.scrollBottom; ++r) {
      let n = this._activeBuffer.lines.get(this._activeBuffer.ybase + r);
      n.insertCells(0, i, this._activeBuffer.getNullCell(this._eraseAttrData())), n.isWrapped = false;
    }
    return this._dirtyRowTracker.markRangeDirty(this._activeBuffer.scrollTop, this._activeBuffer.scrollBottom), true;
  }
  insertColumns(e) {
    if (this._activeBuffer.y > this._activeBuffer.scrollBottom || this._activeBuffer.y < this._activeBuffer.scrollTop) return true;
    let i = e.params[0] || 1;
    for (let r = this._activeBuffer.scrollTop; r <= this._activeBuffer.scrollBottom; ++r) {
      let n = this._activeBuffer.lines.get(this._activeBuffer.ybase + r);
      n.insertCells(this._activeBuffer.x, i, this._activeBuffer.getNullCell(this._eraseAttrData())), n.isWrapped = false;
    }
    return this._dirtyRowTracker.markRangeDirty(this._activeBuffer.scrollTop, this._activeBuffer.scrollBottom), true;
  }
  deleteColumns(e) {
    if (this._activeBuffer.y > this._activeBuffer.scrollBottom || this._activeBuffer.y < this._activeBuffer.scrollTop) return true;
    let i = e.params[0] || 1;
    for (let r = this._activeBuffer.scrollTop; r <= this._activeBuffer.scrollBottom; ++r) {
      let n = this._activeBuffer.lines.get(this._activeBuffer.ybase + r);
      n.deleteCells(this._activeBuffer.x, i, this._activeBuffer.getNullCell(this._eraseAttrData())), n.isWrapped = false;
    }
    return this._dirtyRowTracker.markRangeDirty(this._activeBuffer.scrollTop, this._activeBuffer.scrollBottom), true;
  }
  eraseChars(e) {
    this._restrictCursor();
    let i = this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y);
    return i && (i.replaceCells(this._activeBuffer.x, this._activeBuffer.x + (e.params[0] || 1), this._activeBuffer.getNullCell(this._eraseAttrData())), this._dirtyRowTracker.markDirty(this._activeBuffer.y)), true;
  }
  repeatPrecedingCharacter(e) {
    let i = this._parser.precedingJoinState;
    if (!i) return true;
    let r = e.params[0] || 1, n = Ae.extractWidth(i), o2 = this._activeBuffer.x - n, a = this._activeBuffer.lines.get(this._activeBuffer.ybase + this._activeBuffer.y).getString(o2), u = new Uint32Array(a.length * r), h2 = 0;
    for (let d = 0; d < a.length; ) {
      let _2 = a.codePointAt(d) || 0;
      u[h2++] = _2, d += _2 > 65535 ? 2 : 1;
    }
    let c = h2;
    for (let d = 1; d < r; ++d) u.copyWithin(c, 0, h2), c += h2;
    return this.print(u, 0, c), true;
  }
  sendDeviceAttributesPrimary(e) {
    return e.params[0] > 0 || (this._is("xterm") || this._is("rxvt-unicode") || this._is("screen") ? this._coreService.triggerDataEvent(b.ESC + "[?1;2c") : this._is("linux") && this._coreService.triggerDataEvent(b.ESC + "[?6c")), true;
  }
  sendDeviceAttributesSecondary(e) {
    return e.params[0] > 0 || (this._is("xterm") ? this._coreService.triggerDataEvent(b.ESC + "[>0;276;0c") : this._is("rxvt-unicode") ? this._coreService.triggerDataEvent(b.ESC + "[>85;95;0c") : this._is("linux") ? this._coreService.triggerDataEvent(e.params[0] + "c") : this._is("screen") && this._coreService.triggerDataEvent(b.ESC + "[>83;40003;0c")), true;
  }
  _is(e) {
    return (this._optionsService.rawOptions.termName + "").indexOf(e) === 0;
  }
  setMode(e) {
    for (let i = 0; i < e.length; i++) switch (e.params[i]) {
      case 4:
        this._coreService.modes.insertMode = true;
        break;
      case 20:
        this._optionsService.options.convertEol = true;
        break;
    }
    return true;
  }
  setModePrivate(e) {
    for (let i = 0; i < e.length; i++) switch (e.params[i]) {
      case 1:
        this._coreService.decPrivateModes.applicationCursorKeys = true;
        break;
      case 2:
        this._charsetService.setgCharset(0, Je), this._charsetService.setgCharset(1, Je), this._charsetService.setgCharset(2, Je), this._charsetService.setgCharset(3, Je);
        break;
      case 3:
        this._optionsService.rawOptions.windowOptions.setWinLines && (this._bufferService.resize(132, this._bufferService.rows), this._onRequestReset.fire());
        break;
      case 6:
        this._coreService.decPrivateModes.origin = true, this._setCursor(0, 0);
        break;
      case 7:
        this._coreService.decPrivateModes.wraparound = true;
        break;
      case 12:
        this._optionsService.options.cursorBlink = true;
        break;
      case 45:
        this._coreService.decPrivateModes.reverseWraparound = true;
        break;
      case 66:
        this._logService.debug("Serial port requested application keypad."), this._coreService.decPrivateModes.applicationKeypad = true, this._onRequestSyncScrollBar.fire();
        break;
      case 9:
        this._coreMouseService.activeProtocol = "X10";
        break;
      case 1e3:
        this._coreMouseService.activeProtocol = "VT200";
        break;
      case 1002:
        this._coreMouseService.activeProtocol = "DRAG";
        break;
      case 1003:
        this._coreMouseService.activeProtocol = "ANY";
        break;
      case 1004:
        this._coreService.decPrivateModes.sendFocus = true, this._onRequestSendFocus.fire();
        break;
      case 1005:
        this._logService.debug("DECSET 1005 not supported (see #2507)");
        break;
      case 1006:
        this._coreMouseService.activeEncoding = "SGR";
        break;
      case 1015:
        this._logService.debug("DECSET 1015 not supported (see #2507)");
        break;
      case 1016:
        this._coreMouseService.activeEncoding = "SGR_PIXELS";
        break;
      case 25:
        this._coreService.isCursorHidden = false;
        break;
      case 1048:
        this.saveCursor();
        break;
      case 1049:
        this.saveCursor();
      case 47:
      case 1047:
        this._bufferService.buffers.activateAltBuffer(this._eraseAttrData()), this._coreService.isCursorInitialized = true, this._onRequestRefreshRows.fire(void 0), this._onRequestSyncScrollBar.fire();
        break;
      case 2004:
        this._coreService.decPrivateModes.bracketedPasteMode = true;
        break;
      case 2026:
        this._coreService.decPrivateModes.synchronizedOutput = true;
        break;
    }
    return true;
  }
  resetMode(e) {
    for (let i = 0; i < e.length; i++) switch (e.params[i]) {
      case 4:
        this._coreService.modes.insertMode = false;
        break;
      case 20:
        this._optionsService.options.convertEol = false;
        break;
    }
    return true;
  }
  resetModePrivate(e) {
    for (let i = 0; i < e.length; i++) switch (e.params[i]) {
      case 1:
        this._coreService.decPrivateModes.applicationCursorKeys = false;
        break;
      case 3:
        this._optionsService.rawOptions.windowOptions.setWinLines && (this._bufferService.resize(80, this._bufferService.rows), this._onRequestReset.fire());
        break;
      case 6:
        this._coreService.decPrivateModes.origin = false, this._setCursor(0, 0);
        break;
      case 7:
        this._coreService.decPrivateModes.wraparound = false;
        break;
      case 12:
        this._optionsService.options.cursorBlink = false;
        break;
      case 45:
        this._coreService.decPrivateModes.reverseWraparound = false;
        break;
      case 66:
        this._logService.debug("Switching back to normal keypad."), this._coreService.decPrivateModes.applicationKeypad = false, this._onRequestSyncScrollBar.fire();
        break;
      case 9:
      case 1e3:
      case 1002:
      case 1003:
        this._coreMouseService.activeProtocol = "NONE";
        break;
      case 1004:
        this._coreService.decPrivateModes.sendFocus = false;
        break;
      case 1005:
        this._logService.debug("DECRST 1005 not supported (see #2507)");
        break;
      case 1006:
        this._coreMouseService.activeEncoding = "DEFAULT";
        break;
      case 1015:
        this._logService.debug("DECRST 1015 not supported (see #2507)");
        break;
      case 1016:
        this._coreMouseService.activeEncoding = "DEFAULT";
        break;
      case 25:
        this._coreService.isCursorHidden = true;
        break;
      case 1048:
        this.restoreCursor();
        break;
      case 1049:
      case 47:
      case 1047:
        this._bufferService.buffers.activateNormalBuffer(), e.params[i] === 1049 && this.restoreCursor(), this._coreService.isCursorInitialized = true, this._onRequestRefreshRows.fire(void 0), this._onRequestSyncScrollBar.fire();
        break;
      case 2004:
        this._coreService.decPrivateModes.bracketedPasteMode = false;
        break;
      case 2026:
        this._coreService.decPrivateModes.synchronizedOutput = false, this._onRequestRefreshRows.fire(void 0);
        break;
    }
    return true;
  }
  requestMode(e, i) {
    let r;
    ((P) => (P[P.NOT_RECOGNIZED = 0] = "NOT_RECOGNIZED", P[P.SET = 1] = "SET", P[P.RESET = 2] = "RESET", P[P.PERMANENTLY_SET = 3] = "PERMANENTLY_SET", P[P.PERMANENTLY_RESET = 4] = "PERMANENTLY_RESET"))(r || (r = {}));
    let n = this._coreService.decPrivateModes, { activeProtocol: o2, activeEncoding: l } = this._coreMouseService, a = this._coreService, { buffers: u, cols: h2 } = this._bufferService, { active: c, alt: d } = u, _2 = this._optionsService.rawOptions, p = (A, R) => (a.triggerDataEvent(`${b.ESC}[${i ? "" : "?"}${A};${R}$y`), true), m = (A) => A ? 1 : 2, f = e.params[0];
    return i ? f === 2 ? p(f, 4) : f === 4 ? p(f, m(a.modes.insertMode)) : f === 12 ? p(f, 3) : f === 20 ? p(f, m(_2.convertEol)) : p(f, 0) : f === 1 ? p(f, m(n.applicationCursorKeys)) : f === 3 ? p(f, _2.windowOptions.setWinLines ? h2 === 80 ? 2 : h2 === 132 ? 1 : 0 : 0) : f === 6 ? p(f, m(n.origin)) : f === 7 ? p(f, m(n.wraparound)) : f === 8 ? p(f, 3) : f === 9 ? p(f, m(o2 === "X10")) : f === 12 ? p(f, m(_2.cursorBlink)) : f === 25 ? p(f, m(!a.isCursorHidden)) : f === 45 ? p(f, m(n.reverseWraparound)) : f === 66 ? p(f, m(n.applicationKeypad)) : f === 67 ? p(f, 4) : f === 1e3 ? p(f, m(o2 === "VT200")) : f === 1002 ? p(f, m(o2 === "DRAG")) : f === 1003 ? p(f, m(o2 === "ANY")) : f === 1004 ? p(f, m(n.sendFocus)) : f === 1005 ? p(f, 4) : f === 1006 ? p(f, m(l === "SGR")) : f === 1015 ? p(f, 4) : f === 1016 ? p(f, m(l === "SGR_PIXELS")) : f === 1048 ? p(f, 1) : f === 47 || f === 1047 || f === 1049 ? p(f, m(c === d)) : f === 2004 ? p(f, m(n.bracketedPasteMode)) : f === 2026 ? p(f, m(n.synchronizedOutput)) : p(f, 0);
  }
  _updateAttrColor(e, i, r, n, o2) {
    return i === 2 ? (e |= 50331648, e &= -16777216, e |= De.fromColorRGB([r, n, o2])) : i === 5 && (e &= -50331904, e |= 33554432 | r & 255), e;
  }
  _extractColor(e, i, r) {
    let n = [0, 0, -1, 0, 0, 0], o2 = 0, l = 0;
    do {
      if (n[l + o2] = e.params[i + l], e.hasSubParams(i + l)) {
        let a = e.getSubParams(i + l), u = 0;
        do
          n[1] === 5 && (o2 = 1), n[l + u + 1 + o2] = a[u];
        while (++u < a.length && u + l + 1 + o2 < n.length);
        break;
      }
      if (n[1] === 5 && l + o2 >= 2 || n[1] === 2 && l + o2 >= 5) break;
      n[1] && (o2 = 1);
    } while (++l + i < e.length && l + o2 < n.length);
    for (let a = 2; a < n.length; ++a) n[a] === -1 && (n[a] = 0);
    switch (n[0]) {
      case 38:
        r.fg = this._updateAttrColor(r.fg, n[1], n[3], n[4], n[5]);
        break;
      case 48:
        r.bg = this._updateAttrColor(r.bg, n[1], n[3], n[4], n[5]);
        break;
      case 58:
        r.extended = r.extended.clone(), r.extended.underlineColor = this._updateAttrColor(r.extended.underlineColor, n[1], n[3], n[4], n[5]);
    }
    return l;
  }
  _processUnderline(e, i) {
    i.extended = i.extended.clone(), (!~e || e > 5) && (e = 1), i.extended.underlineStyle = e, i.fg |= 268435456, e === 0 && (i.fg &= -268435457), i.updateExtended();
  }
  _processSGR0(e) {
    e.fg = X2.fg, e.bg = X2.bg, e.extended = e.extended.clone(), e.extended.underlineStyle = 0, e.extended.underlineColor &= -67108864, e.updateExtended();
  }
  charAttributes(e) {
    if (e.length === 1 && e.params[0] === 0) return this._processSGR0(this._curAttrData), true;
    let i = e.length, r, n = this._curAttrData;
    for (let o2 = 0; o2 < i; o2++) r = e.params[o2], r >= 30 && r <= 37 ? (n.fg &= -50331904, n.fg |= 16777216 | r - 30) : r >= 40 && r <= 47 ? (n.bg &= -50331904, n.bg |= 16777216 | r - 40) : r >= 90 && r <= 97 ? (n.fg &= -50331904, n.fg |= 16777216 | r - 90 | 8) : r >= 100 && r <= 107 ? (n.bg &= -50331904, n.bg |= 16777216 | r - 100 | 8) : r === 0 ? this._processSGR0(n) : r === 1 ? n.fg |= 134217728 : r === 3 ? n.bg |= 67108864 : r === 4 ? (n.fg |= 268435456, this._processUnderline(e.hasSubParams(o2) ? e.getSubParams(o2)[0] : 1, n)) : r === 5 ? n.fg |= 536870912 : r === 7 ? n.fg |= 67108864 : r === 8 ? n.fg |= 1073741824 : r === 9 ? n.fg |= 2147483648 : r === 2 ? n.bg |= 134217728 : r === 21 ? this._processUnderline(2, n) : r === 22 ? (n.fg &= -134217729, n.bg &= -134217729) : r === 23 ? n.bg &= -67108865 : r === 24 ? (n.fg &= -268435457, this._processUnderline(0, n)) : r === 25 ? n.fg &= -536870913 : r === 27 ? n.fg &= -67108865 : r === 28 ? n.fg &= -1073741825 : r === 29 ? n.fg &= 2147483647 : r === 39 ? (n.fg &= -67108864, n.fg |= X2.fg & 16777215) : r === 49 ? (n.bg &= -67108864, n.bg |= X2.bg & 16777215) : r === 38 || r === 48 || r === 58 ? o2 += this._extractColor(e, o2, n) : r === 53 ? n.bg |= 1073741824 : r === 55 ? n.bg &= -1073741825 : r === 59 ? (n.extended = n.extended.clone(), n.extended.underlineColor = -1, n.updateExtended()) : r === 100 ? (n.fg &= -67108864, n.fg |= X2.fg & 16777215, n.bg &= -67108864, n.bg |= X2.bg & 16777215) : this._logService.debug("Unknown SGR attribute: %d.", r);
    return true;
  }
  deviceStatus(e) {
    switch (e.params[0]) {
      case 5:
        this._coreService.triggerDataEvent(`${b.ESC}[0n`);
        break;
      case 6:
        let i = this._activeBuffer.y + 1, r = this._activeBuffer.x + 1;
        this._coreService.triggerDataEvent(`${b.ESC}[${i};${r}R`);
        break;
    }
    return true;
  }
  deviceStatusPrivate(e) {
    switch (e.params[0]) {
      case 6:
        let i = this._activeBuffer.y + 1, r = this._activeBuffer.x + 1;
        this._coreService.triggerDataEvent(`${b.ESC}[?${i};${r}R`);
        break;
      case 15:
        break;
      case 25:
        break;
      case 26:
        break;
      case 53:
        break;
    }
    return true;
  }
  softReset(e) {
    return this._coreService.isCursorHidden = false, this._onRequestSyncScrollBar.fire(), this._activeBuffer.scrollTop = 0, this._activeBuffer.scrollBottom = this._bufferService.rows - 1, this._curAttrData = X2.clone(), this._coreService.reset(), this._charsetService.reset(), this._activeBuffer.savedX = 0, this._activeBuffer.savedY = this._activeBuffer.ybase, this._activeBuffer.savedCurAttrData.fg = this._curAttrData.fg, this._activeBuffer.savedCurAttrData.bg = this._curAttrData.bg, this._activeBuffer.savedCharset = this._charsetService.charset, this._coreService.decPrivateModes.origin = false, true;
  }
  setCursorStyle(e) {
    let i = e.length === 0 ? 1 : e.params[0];
    if (i === 0) this._coreService.decPrivateModes.cursorStyle = void 0, this._coreService.decPrivateModes.cursorBlink = void 0;
    else {
      switch (i) {
        case 1:
        case 2:
          this._coreService.decPrivateModes.cursorStyle = "block";
          break;
        case 3:
        case 4:
          this._coreService.decPrivateModes.cursorStyle = "underline";
          break;
        case 5:
        case 6:
          this._coreService.decPrivateModes.cursorStyle = "bar";
          break;
      }
      let r = i % 2 === 1;
      this._coreService.decPrivateModes.cursorBlink = r;
    }
    return true;
  }
  setScrollRegion(e) {
    let i = e.params[0] || 1, r;
    return (e.length < 2 || (r = e.params[1]) > this._bufferService.rows || r === 0) && (r = this._bufferService.rows), r > i && (this._activeBuffer.scrollTop = i - 1, this._activeBuffer.scrollBottom = r - 1, this._setCursor(0, 0)), true;
  }
  windowOptions(e) {
    if (!bl(e.params[0], this._optionsService.rawOptions.windowOptions)) return true;
    let i = e.length > 1 ? e.params[1] : 0;
    switch (e.params[0]) {
      case 14:
        i !== 2 && this._onRequestWindowsOptionsReport.fire(0);
        break;
      case 16:
        this._onRequestWindowsOptionsReport.fire(1);
        break;
      case 18:
        this._bufferService && this._coreService.triggerDataEvent(`${b.ESC}[8;${this._bufferService.rows};${this._bufferService.cols}t`);
        break;
      case 22:
        (i === 0 || i === 2) && (this._windowTitleStack.push(this._windowTitle), this._windowTitleStack.length > _l && this._windowTitleStack.shift()), (i === 0 || i === 1) && (this._iconNameStack.push(this._iconName), this._iconNameStack.length > _l && this._iconNameStack.shift());
        break;
      case 23:
        (i === 0 || i === 2) && this._windowTitleStack.length && this.setTitle(this._windowTitleStack.pop()), (i === 0 || i === 1) && this._iconNameStack.length && this.setIconName(this._iconNameStack.pop());
        break;
    }
    return true;
  }
  saveCursor(e) {
    return this._activeBuffer.savedX = this._activeBuffer.x, this._activeBuffer.savedY = this._activeBuffer.ybase + this._activeBuffer.y, this._activeBuffer.savedCurAttrData.fg = this._curAttrData.fg, this._activeBuffer.savedCurAttrData.bg = this._curAttrData.bg, this._activeBuffer.savedCharset = this._charsetService.charset, true;
  }
  restoreCursor(e) {
    return this._activeBuffer.x = this._activeBuffer.savedX || 0, this._activeBuffer.y = Math.max(this._activeBuffer.savedY - this._activeBuffer.ybase, 0), this._curAttrData.fg = this._activeBuffer.savedCurAttrData.fg, this._curAttrData.bg = this._activeBuffer.savedCurAttrData.bg, this._charsetService.charset = this._savedCharset, this._activeBuffer.savedCharset && (this._charsetService.charset = this._activeBuffer.savedCharset), this._restrictCursor(), true;
  }
  setTitle(e) {
    return this._windowTitle = e, this._onTitleChange.fire(e), true;
  }
  setIconName(e) {
    return this._iconName = e, true;
  }
  setOrReportIndexedColor(e) {
    let i = [], r = e.split(";");
    for (; r.length > 1; ) {
      let n = r.shift(), o2 = r.shift();
      if (/^\d+$/.exec(n)) {
        let l = parseInt(n);
        if (Sl(l)) if (o2 === "?") i.push({ type: 0, index: l });
        else {
          let a = Ws(o2);
          a && i.push({ type: 1, index: l, color: a });
        }
      }
    }
    return i.length && this._onColor.fire(i), true;
  }
  setHyperlink(e) {
    let i = e.indexOf(";");
    if (i === -1) return true;
    let r = e.slice(0, i).trim(), n = e.slice(i + 1);
    return n ? this._createHyperlink(r, n) : r.trim() ? false : this._finishHyperlink();
  }
  _createHyperlink(e, i) {
    this._getCurrentLinkId() && this._finishHyperlink();
    let r = e.split(":"), n, o2 = r.findIndex((l) => l.startsWith("id="));
    return o2 !== -1 && (n = r[o2].slice(3) || void 0), this._curAttrData.extended = this._curAttrData.extended.clone(), this._curAttrData.extended.urlId = this._oscLinkService.registerLink({ id: n, uri: i }), this._curAttrData.updateExtended(), true;
  }
  _finishHyperlink() {
    return this._curAttrData.extended = this._curAttrData.extended.clone(), this._curAttrData.extended.urlId = 0, this._curAttrData.updateExtended(), true;
  }
  _setOrReportSpecialColor(e, i) {
    let r = e.split(";");
    for (let n = 0; n < r.length && !(i >= this._specialColors.length); ++n, ++i) if (r[n] === "?") this._onColor.fire([{ type: 0, index: this._specialColors[i] }]);
    else {
      let o2 = Ws(r[n]);
      o2 && this._onColor.fire([{ type: 1, index: this._specialColors[i], color: o2 }]);
    }
    return true;
  }
  setOrReportFgColor(e) {
    return this._setOrReportSpecialColor(e, 0);
  }
  setOrReportBgColor(e) {
    return this._setOrReportSpecialColor(e, 1);
  }
  setOrReportCursorColor(e) {
    return this._setOrReportSpecialColor(e, 2);
  }
  restoreIndexedColor(e) {
    if (!e) return this._onColor.fire([{ type: 2 }]), true;
    let i = [], r = e.split(";");
    for (let n = 0; n < r.length; ++n) if (/^\d+$/.exec(r[n])) {
      let o2 = parseInt(r[n]);
      Sl(o2) && i.push({ type: 2, index: o2 });
    }
    return i.length && this._onColor.fire(i), true;
  }
  restoreFgColor(e) {
    return this._onColor.fire([{ type: 2, index: 256 }]), true;
  }
  restoreBgColor(e) {
    return this._onColor.fire([{ type: 2, index: 257 }]), true;
  }
  restoreCursorColor(e) {
    return this._onColor.fire([{ type: 2, index: 258 }]), true;
  }
  nextLine() {
    return this._activeBuffer.x = 0, this.index(), true;
  }
  keypadApplicationMode() {
    return this._logService.debug("Serial port requested application keypad."), this._coreService.decPrivateModes.applicationKeypad = true, this._onRequestSyncScrollBar.fire(), true;
  }
  keypadNumericMode() {
    return this._logService.debug("Switching back to normal keypad."), this._coreService.decPrivateModes.applicationKeypad = false, this._onRequestSyncScrollBar.fire(), true;
  }
  selectDefaultCharset() {
    return this._charsetService.setgLevel(0), this._charsetService.setgCharset(0, Je), true;
  }
  selectCharset(e) {
    return e.length !== 2 ? (this.selectDefaultCharset(), true) : (e[0] === "/" || this._charsetService.setgCharset(mc[e[0]], ne[e[1]] || Je), true);
  }
  index() {
    return this._restrictCursor(), this._activeBuffer.y++, this._activeBuffer.y === this._activeBuffer.scrollBottom + 1 ? (this._activeBuffer.y--, this._bufferService.scroll(this._eraseAttrData())) : this._activeBuffer.y >= this._bufferService.rows && (this._activeBuffer.y = this._bufferService.rows - 1), this._restrictCursor(), true;
  }
  tabSet() {
    return this._activeBuffer.tabs[this._activeBuffer.x] = true, true;
  }
  reverseIndex() {
    if (this._restrictCursor(), this._activeBuffer.y === this._activeBuffer.scrollTop) {
      let e = this._activeBuffer.scrollBottom - this._activeBuffer.scrollTop;
      this._activeBuffer.lines.shiftElements(this._activeBuffer.ybase + this._activeBuffer.y, e, 1), this._activeBuffer.lines.set(this._activeBuffer.ybase + this._activeBuffer.y, this._activeBuffer.getBlankLine(this._eraseAttrData())), this._dirtyRowTracker.markRangeDirty(this._activeBuffer.scrollTop, this._activeBuffer.scrollBottom);
    } else this._activeBuffer.y--, this._restrictCursor();
    return true;
  }
  fullReset() {
    return this._parser.reset(), this._onRequestReset.fire(), true;
  }
  reset() {
    this._curAttrData = X2.clone(), this._eraseAttrDataInternal = X2.clone();
  }
  _eraseAttrData() {
    return this._eraseAttrDataInternal.bg &= -67108864, this._eraseAttrDataInternal.bg |= this._curAttrData.bg & 67108863, this._eraseAttrDataInternal;
  }
  setgLevel(e) {
    return this._charsetService.setgLevel(e), true;
  }
  screenAlignmentPattern() {
    let e = new q();
    e.content = 1 << 22 | 69, e.fg = this._curAttrData.fg, e.bg = this._curAttrData.bg, this._setCursor(0, 0);
    for (let i = 0; i < this._bufferService.rows; ++i) {
      let r = this._activeBuffer.ybase + this._activeBuffer.y + i, n = this._activeBuffer.lines.get(r);
      n && (n.fill(e), n.isWrapped = false);
    }
    return this._dirtyRowTracker.markAllDirty(), this._setCursor(0, 0), true;
  }
  requestStatusString(e, i) {
    let r = (a) => (this._coreService.triggerDataEvent(`${b.ESC}${a}${b.ESC}\\`), true), n = this._bufferService.buffer, o2 = this._optionsService.rawOptions, l = { block: 2, underline: 4, bar: 6 };
    return r(e === '"q' ? `P1$r${this._curAttrData.isProtected() ? 1 : 0}"q` : e === '"p' ? 'P1$r61;1"p' : e === "r" ? `P1$r${n.scrollTop + 1};${n.scrollBottom + 1}r` : e === "m" ? "P1$r0m" : e === " q" ? `P1$r${l[o2.cursorStyle] - (o2.cursorBlink ? 1 : 0)} q` : "P0$r");
  }
  markRangeDirty(e, i) {
    this._dirtyRowTracker.markRangeDirty(e, i);
  }
};
var Zi = class {
  constructor(t) {
    this._bufferService = t;
    this.clearRange();
  }
  clearRange() {
    this.start = this._bufferService.buffer.y, this.end = this._bufferService.buffer.y;
  }
  markDirty(t) {
    t < this.start ? this.start = t : t > this.end && (this.end = t);
  }
  markRangeDirty(t, e) {
    t > e && (gl = t, t = e, e = gl), t < this.start && (this.start = t), e > this.end && (this.end = e);
  }
  markAllDirty() {
    this.markRangeDirty(0, this._bufferService.rows - 1);
  }
};
Zi = M([S(0, F)], Zi);
function Sl(s15) {
  return 0 <= s15 && s15 < 256;
}
var _c = 5e7;
var El = 12;
var bc = 50;
var gn = class extends D {
  constructor(e) {
    super();
    this._action = e;
    this._writeBuffer = [];
    this._callbacks = [];
    this._pendingData = 0;
    this._bufferOffset = 0;
    this._isSyncWriting = false;
    this._syncCalls = 0;
    this._didUserInput = false;
    this._onWriteParsed = this._register(new v());
    this.onWriteParsed = this._onWriteParsed.event;
  }
  handleUserInput() {
    this._didUserInput = true;
  }
  writeSync(e, i) {
    if (i !== void 0 && this._syncCalls > i) {
      this._syncCalls = 0;
      return;
    }
    if (this._pendingData += e.length, this._writeBuffer.push(e), this._callbacks.push(void 0), this._syncCalls++, this._isSyncWriting) return;
    this._isSyncWriting = true;
    let r;
    for (; r = this._writeBuffer.shift(); ) {
      this._action(r);
      let n = this._callbacks.shift();
      n && n();
    }
    this._pendingData = 0, this._bufferOffset = 2147483647, this._isSyncWriting = false, this._syncCalls = 0;
  }
  write(e, i) {
    if (this._pendingData > _c) throw new Error("write data discarded, use flow control to avoid losing data");
    if (!this._writeBuffer.length) {
      if (this._bufferOffset = 0, this._didUserInput) {
        this._didUserInput = false, this._pendingData += e.length, this._writeBuffer.push(e), this._callbacks.push(i), this._innerWrite();
        return;
      }
      setTimeout(() => this._innerWrite());
    }
    this._pendingData += e.length, this._writeBuffer.push(e), this._callbacks.push(i);
  }
  _innerWrite(e = 0, i = true) {
    let r = e || performance.now();
    for (; this._writeBuffer.length > this._bufferOffset; ) {
      let n = this._writeBuffer[this._bufferOffset], o2 = this._action(n, i);
      if (o2) {
        let a = (u) => performance.now() - r >= El ? setTimeout(() => this._innerWrite(0, u)) : this._innerWrite(r, u);
        o2.catch((u) => (queueMicrotask(() => {
          throw u;
        }), Promise.resolve(false))).then(a);
        return;
      }
      let l = this._callbacks[this._bufferOffset];
      if (l && l(), this._bufferOffset++, this._pendingData -= n.length, performance.now() - r >= El) break;
    }
    this._writeBuffer.length > this._bufferOffset ? (this._bufferOffset > bc && (this._writeBuffer = this._writeBuffer.slice(this._bufferOffset), this._callbacks = this._callbacks.slice(this._bufferOffset), this._bufferOffset = 0), setTimeout(() => this._innerWrite())) : (this._writeBuffer.length = 0, this._callbacks.length = 0, this._pendingData = 0, this._bufferOffset = 0), this._onWriteParsed.fire();
  }
};
var ui = class {
  constructor(t) {
    this._bufferService = t;
    this._nextId = 1;
    this._entriesWithId = /* @__PURE__ */ new Map();
    this._dataByLinkId = /* @__PURE__ */ new Map();
  }
  registerLink(t) {
    let e = this._bufferService.buffer;
    if (t.id === void 0) {
      let a = e.addMarker(e.ybase + e.y), u = { data: t, id: this._nextId++, lines: [a] };
      return a.onDispose(() => this._removeMarkerFromLink(u, a)), this._dataByLinkId.set(u.id, u), u.id;
    }
    let i = t, r = this._getEntryIdKey(i), n = this._entriesWithId.get(r);
    if (n) return this.addLineToLink(n.id, e.ybase + e.y), n.id;
    let o2 = e.addMarker(e.ybase + e.y), l = { id: this._nextId++, key: this._getEntryIdKey(i), data: i, lines: [o2] };
    return o2.onDispose(() => this._removeMarkerFromLink(l, o2)), this._entriesWithId.set(l.key, l), this._dataByLinkId.set(l.id, l), l.id;
  }
  addLineToLink(t, e) {
    let i = this._dataByLinkId.get(t);
    if (i && i.lines.every((r) => r.line !== e)) {
      let r = this._bufferService.buffer.addMarker(e);
      i.lines.push(r), r.onDispose(() => this._removeMarkerFromLink(i, r));
    }
  }
  getLinkData(t) {
    return this._dataByLinkId.get(t)?.data;
  }
  _getEntryIdKey(t) {
    return `${t.id};;${t.uri}`;
  }
  _removeMarkerFromLink(t, e) {
    let i = t.lines.indexOf(e);
    i !== -1 && (t.lines.splice(i, 1), t.lines.length === 0 && (t.data.id !== void 0 && this._entriesWithId.delete(t.key), this._dataByLinkId.delete(t.id)));
  }
};
ui = M([S(0, F)], ui);
var Tl = false;
var Sn = class extends D {
  constructor(e) {
    super();
    this._windowsWrappingHeuristics = this._register(new ye());
    this._onBinary = this._register(new v());
    this.onBinary = this._onBinary.event;
    this._onData = this._register(new v());
    this.onData = this._onData.event;
    this._onLineFeed = this._register(new v());
    this.onLineFeed = this._onLineFeed.event;
    this._onResize = this._register(new v());
    this.onResize = this._onResize.event;
    this._onWriteParsed = this._register(new v());
    this.onWriteParsed = this._onWriteParsed.event;
    this._onScroll = this._register(new v());
    this._instantiationService = new ln(), this.optionsService = this._register(new dn(e)), this._instantiationService.setService(H, this.optionsService), this._bufferService = this._register(this._instantiationService.createInstance(ni)), this._instantiationService.setService(F, this._bufferService), this._logService = this._register(this._instantiationService.createInstance(ii)), this._instantiationService.setService(nr, this._logService), this.coreService = this._register(this._instantiationService.createInstance(li)), this._instantiationService.setService(ge, this.coreService), this.coreMouseService = this._register(this._instantiationService.createInstance(ai)), this._instantiationService.setService(rr, this.coreMouseService), this.unicodeService = this._register(this._instantiationService.createInstance(Ae)), this._instantiationService.setService(Js, this.unicodeService), this._charsetService = this._instantiationService.createInstance(pn), this._instantiationService.setService(Zs, this._charsetService), this._oscLinkService = this._instantiationService.createInstance(ui), this._instantiationService.setService(sr, this._oscLinkService), this._inputHandler = this._register(new vn(this._bufferService, this._charsetService, this.coreService, this._logService, this.optionsService, this._oscLinkService, this.coreMouseService, this.unicodeService)), this._register($.forward(this._inputHandler.onLineFeed, this._onLineFeed)), this._register(this._inputHandler), this._register($.forward(this._bufferService.onResize, this._onResize)), this._register($.forward(this.coreService.onData, this._onData)), this._register($.forward(this.coreService.onBinary, this._onBinary)), this._register(this.coreService.onRequestScrollToBottom(() => this.scrollToBottom(true))), this._register(this.coreService.onUserInput(() => this._writeBuffer.handleUserInput())), this._register(this.optionsService.onMultipleOptionChange(["windowsMode", "windowsPty"], () => this._handleWindowsPtyOptionChange())), this._register(this._bufferService.onScroll(() => {
      this._onScroll.fire({ position: this._bufferService.buffer.ydisp }), this._inputHandler.markRangeDirty(this._bufferService.buffer.scrollTop, this._bufferService.buffer.scrollBottom);
    })), this._writeBuffer = this._register(new gn((i, r) => this._inputHandler.parse(i, r))), this._register($.forward(this._writeBuffer.onWriteParsed, this._onWriteParsed));
  }
  get onScroll() {
    return this._onScrollApi || (this._onScrollApi = this._register(new v()), this._onScroll.event((e) => {
      this._onScrollApi?.fire(e.position);
    })), this._onScrollApi.event;
  }
  get cols() {
    return this._bufferService.cols;
  }
  get rows() {
    return this._bufferService.rows;
  }
  get buffers() {
    return this._bufferService.buffers;
  }
  get options() {
    return this.optionsService.options;
  }
  set options(e) {
    for (let i in e) this.optionsService.options[i] = e[i];
  }
  write(e, i) {
    this._writeBuffer.write(e, i);
  }
  writeSync(e, i) {
    this._logService.logLevel <= 3 && !Tl && (this._logService.warn("writeSync is unreliable and will be removed soon."), Tl = true), this._writeBuffer.writeSync(e, i);
  }
  input(e, i = true) {
    this.coreService.triggerDataEvent(e, i);
  }
  resize(e, i) {
    isNaN(e) || isNaN(i) || (e = Math.max(e, ks), i = Math.max(i, Cs), this._bufferService.resize(e, i));
  }
  scroll(e, i = false) {
    this._bufferService.scroll(e, i);
  }
  scrollLines(e, i) {
    this._bufferService.scrollLines(e, i);
  }
  scrollPages(e) {
    this.scrollLines(e * (this.rows - 1));
  }
  scrollToTop() {
    this.scrollLines(-this._bufferService.buffer.ydisp);
  }
  scrollToBottom(e) {
    this.scrollLines(this._bufferService.buffer.ybase - this._bufferService.buffer.ydisp);
  }
  scrollToLine(e) {
    let i = e - this._bufferService.buffer.ydisp;
    i !== 0 && this.scrollLines(i);
  }
  registerEscHandler(e, i) {
    return this._inputHandler.registerEscHandler(e, i);
  }
  registerDcsHandler(e, i) {
    return this._inputHandler.registerDcsHandler(e, i);
  }
  registerCsiHandler(e, i) {
    return this._inputHandler.registerCsiHandler(e, i);
  }
  registerOscHandler(e, i) {
    return this._inputHandler.registerOscHandler(e, i);
  }
  _setup() {
    this._handleWindowsPtyOptionChange();
  }
  reset() {
    this._inputHandler.reset(), this._bufferService.reset(), this._charsetService.reset(), this.coreService.reset(), this.coreMouseService.reset();
  }
  _handleWindowsPtyOptionChange() {
    let e = false, i = this.optionsService.rawOptions.windowsPty;
    i && i.buildNumber !== void 0 && i.buildNumber !== void 0 ? e = i.backend === "conpty" && i.buildNumber < 21376 : this.optionsService.rawOptions.windowsMode && (e = true), e ? this._enableWindowsWrappingHeuristics() : this._windowsWrappingHeuristics.clear();
  }
  _enableWindowsWrappingHeuristics() {
    if (!this._windowsWrappingHeuristics.value) {
      let e = [];
      e.push(this.onLineFeed(Bs.bind(null, this._bufferService))), e.push(this.registerCsiHandler({ final: "H" }, () => (Bs(this._bufferService), false))), this._windowsWrappingHeuristics.value = C(() => {
        for (let i of e) i.dispose();
      });
    }
  }
};
var gc = { 48: ["0", ")"], 49: ["1", "!"], 50: ["2", "@"], 51: ["3", "#"], 52: ["4", "$"], 53: ["5", "%"], 54: ["6", "^"], 55: ["7", "&"], 56: ["8", "*"], 57: ["9", "("], 186: [";", ":"], 187: ["=", "+"], 188: [",", "<"], 189: ["-", "_"], 190: [".", ">"], 191: ["/", "?"], 192: ["`", "~"], 219: ["[", "{"], 220: ["\\", "|"], 221: ["]", "}"], 222: ["'", '"'] };
function Il(s15, t, e, i) {
  let r = { type: 0, cancel: false, key: void 0 }, n = (s15.shiftKey ? 1 : 0) | (s15.altKey ? 2 : 0) | (s15.ctrlKey ? 4 : 0) | (s15.metaKey ? 8 : 0);
  switch (s15.keyCode) {
    case 0:
      s15.key === "UIKeyInputUpArrow" ? t ? r.key = b.ESC + "OA" : r.key = b.ESC + "[A" : s15.key === "UIKeyInputLeftArrow" ? t ? r.key = b.ESC + "OD" : r.key = b.ESC + "[D" : s15.key === "UIKeyInputRightArrow" ? t ? r.key = b.ESC + "OC" : r.key = b.ESC + "[C" : s15.key === "UIKeyInputDownArrow" && (t ? r.key = b.ESC + "OB" : r.key = b.ESC + "[B");
      break;
    case 8:
      r.key = s15.ctrlKey ? "\b" : b.DEL, s15.altKey && (r.key = b.ESC + r.key);
      break;
    case 9:
      if (s15.shiftKey) {
        r.key = b.ESC + "[Z";
        break;
      }
      r.key = b.HT, r.cancel = true;
      break;
    case 13:
      r.key = s15.altKey ? b.ESC + b.CR : b.CR, r.cancel = true;
      break;
    case 27:
      r.key = b.ESC, s15.altKey && (r.key = b.ESC + b.ESC), r.cancel = true;
      break;
    case 37:
      if (s15.metaKey) break;
      n ? r.key = b.ESC + "[1;" + (n + 1) + "D" : t ? r.key = b.ESC + "OD" : r.key = b.ESC + "[D";
      break;
    case 39:
      if (s15.metaKey) break;
      n ? r.key = b.ESC + "[1;" + (n + 1) + "C" : t ? r.key = b.ESC + "OC" : r.key = b.ESC + "[C";
      break;
    case 38:
      if (s15.metaKey) break;
      n ? r.key = b.ESC + "[1;" + (n + 1) + "A" : t ? r.key = b.ESC + "OA" : r.key = b.ESC + "[A";
      break;
    case 40:
      if (s15.metaKey) break;
      n ? r.key = b.ESC + "[1;" + (n + 1) + "B" : t ? r.key = b.ESC + "OB" : r.key = b.ESC + "[B";
      break;
    case 45:
      !s15.shiftKey && !s15.ctrlKey && (r.key = b.ESC + "[2~");
      break;
    case 46:
      n ? r.key = b.ESC + "[3;" + (n + 1) + "~" : r.key = b.ESC + "[3~";
      break;
    case 36:
      n ? r.key = b.ESC + "[1;" + (n + 1) + "H" : t ? r.key = b.ESC + "OH" : r.key = b.ESC + "[H";
      break;
    case 35:
      n ? r.key = b.ESC + "[1;" + (n + 1) + "F" : t ? r.key = b.ESC + "OF" : r.key = b.ESC + "[F";
      break;
    case 33:
      s15.shiftKey ? r.type = 2 : s15.ctrlKey ? r.key = b.ESC + "[5;" + (n + 1) + "~" : r.key = b.ESC + "[5~";
      break;
    case 34:
      s15.shiftKey ? r.type = 3 : s15.ctrlKey ? r.key = b.ESC + "[6;" + (n + 1) + "~" : r.key = b.ESC + "[6~";
      break;
    case 112:
      n ? r.key = b.ESC + "[1;" + (n + 1) + "P" : r.key = b.ESC + "OP";
      break;
    case 113:
      n ? r.key = b.ESC + "[1;" + (n + 1) + "Q" : r.key = b.ESC + "OQ";
      break;
    case 114:
      n ? r.key = b.ESC + "[1;" + (n + 1) + "R" : r.key = b.ESC + "OR";
      break;
    case 115:
      n ? r.key = b.ESC + "[1;" + (n + 1) + "S" : r.key = b.ESC + "OS";
      break;
    case 116:
      n ? r.key = b.ESC + "[15;" + (n + 1) + "~" : r.key = b.ESC + "[15~";
      break;
    case 117:
      n ? r.key = b.ESC + "[17;" + (n + 1) + "~" : r.key = b.ESC + "[17~";
      break;
    case 118:
      n ? r.key = b.ESC + "[18;" + (n + 1) + "~" : r.key = b.ESC + "[18~";
      break;
    case 119:
      n ? r.key = b.ESC + "[19;" + (n + 1) + "~" : r.key = b.ESC + "[19~";
      break;
    case 120:
      n ? r.key = b.ESC + "[20;" + (n + 1) + "~" : r.key = b.ESC + "[20~";
      break;
    case 121:
      n ? r.key = b.ESC + "[21;" + (n + 1) + "~" : r.key = b.ESC + "[21~";
      break;
    case 122:
      n ? r.key = b.ESC + "[23;" + (n + 1) + "~" : r.key = b.ESC + "[23~";
      break;
    case 123:
      n ? r.key = b.ESC + "[24;" + (n + 1) + "~" : r.key = b.ESC + "[24~";
      break;
    default:
      if (s15.ctrlKey && !s15.shiftKey && !s15.altKey && !s15.metaKey) s15.keyCode >= 65 && s15.keyCode <= 90 ? r.key = String.fromCharCode(s15.keyCode - 64) : s15.keyCode === 32 ? r.key = b.NUL : s15.keyCode >= 51 && s15.keyCode <= 55 ? r.key = String.fromCharCode(s15.keyCode - 51 + 27) : s15.keyCode === 56 ? r.key = b.DEL : s15.keyCode === 219 ? r.key = b.ESC : s15.keyCode === 220 ? r.key = b.FS : s15.keyCode === 221 && (r.key = b.GS);
      else if ((!e || i) && s15.altKey && !s15.metaKey) {
        let l = gc[s15.keyCode]?.[s15.shiftKey ? 1 : 0];
        if (l) r.key = b.ESC + l;
        else if (s15.keyCode >= 65 && s15.keyCode <= 90) {
          let a = s15.ctrlKey ? s15.keyCode - 64 : s15.keyCode + 32, u = String.fromCharCode(a);
          s15.shiftKey && (u = u.toUpperCase()), r.key = b.ESC + u;
        } else if (s15.keyCode === 32) r.key = b.ESC + (s15.ctrlKey ? b.NUL : " ");
        else if (s15.key === "Dead" && s15.code.startsWith("Key")) {
          let a = s15.code.slice(3, 4);
          s15.shiftKey || (a = a.toLowerCase()), r.key = b.ESC + a, r.cancel = true;
        }
      } else e && !s15.altKey && !s15.ctrlKey && !s15.shiftKey && s15.metaKey ? s15.keyCode === 65 && (r.type = 1) : s15.key && !s15.ctrlKey && !s15.altKey && !s15.metaKey && s15.keyCode >= 48 && s15.key.length === 1 ? r.key = s15.key : s15.key && s15.ctrlKey && (s15.key === "_" && (r.key = b.US), s15.key === "@" && (r.key = b.NUL));
      break;
  }
  return r;
}
var ee = 0;
var En = class {
  constructor(t) {
    this._getKey = t;
    this._array = [];
    this._insertedValues = [];
    this._flushInsertedTask = new Jt();
    this._isFlushingInserted = false;
    this._deletedIndices = [];
    this._flushDeletedTask = new Jt();
    this._isFlushingDeleted = false;
  }
  clear() {
    this._array.length = 0, this._insertedValues.length = 0, this._flushInsertedTask.clear(), this._isFlushingInserted = false, this._deletedIndices.length = 0, this._flushDeletedTask.clear(), this._isFlushingDeleted = false;
  }
  insert(t) {
    this._flushCleanupDeleted(), this._insertedValues.length === 0 && this._flushInsertedTask.enqueue(() => this._flushInserted()), this._insertedValues.push(t);
  }
  _flushInserted() {
    let t = this._insertedValues.sort((n, o2) => this._getKey(n) - this._getKey(o2)), e = 0, i = 0, r = new Array(this._array.length + this._insertedValues.length);
    for (let n = 0; n < r.length; n++) i >= this._array.length || this._getKey(t[e]) <= this._getKey(this._array[i]) ? (r[n] = t[e], e++) : r[n] = this._array[i++];
    this._array = r, this._insertedValues.length = 0;
  }
  _flushCleanupInserted() {
    !this._isFlushingInserted && this._insertedValues.length > 0 && this._flushInsertedTask.flush();
  }
  delete(t) {
    if (this._flushCleanupInserted(), this._array.length === 0) return false;
    let e = this._getKey(t);
    if (e === void 0 || (ee = this._search(e), ee === -1) || this._getKey(this._array[ee]) !== e) return false;
    do
      if (this._array[ee] === t) return this._deletedIndices.length === 0 && this._flushDeletedTask.enqueue(() => this._flushDeleted()), this._deletedIndices.push(ee), true;
    while (++ee < this._array.length && this._getKey(this._array[ee]) === e);
    return false;
  }
  _flushDeleted() {
    this._isFlushingDeleted = true;
    let t = this._deletedIndices.sort((n, o2) => n - o2), e = 0, i = new Array(this._array.length - t.length), r = 0;
    for (let n = 0; n < this._array.length; n++) t[e] === n ? e++ : i[r++] = this._array[n];
    this._array = i, this._deletedIndices.length = 0, this._isFlushingDeleted = false;
  }
  _flushCleanupDeleted() {
    !this._isFlushingDeleted && this._deletedIndices.length > 0 && this._flushDeletedTask.flush();
  }
  *getKeyIterator(t) {
    if (this._flushCleanupInserted(), this._flushCleanupDeleted(), this._array.length !== 0 && (ee = this._search(t), !(ee < 0 || ee >= this._array.length) && this._getKey(this._array[ee]) === t)) do
      yield this._array[ee];
    while (++ee < this._array.length && this._getKey(this._array[ee]) === t);
  }
  forEachByKey(t, e) {
    if (this._flushCleanupInserted(), this._flushCleanupDeleted(), this._array.length !== 0 && (ee = this._search(t), !(ee < 0 || ee >= this._array.length) && this._getKey(this._array[ee]) === t)) do
      e(this._array[ee]);
    while (++ee < this._array.length && this._getKey(this._array[ee]) === t);
  }
  values() {
    return this._flushCleanupInserted(), this._flushCleanupDeleted(), [...this._array].values();
  }
  _search(t) {
    let e = 0, i = this._array.length - 1;
    for (; i >= e; ) {
      let r = e + i >> 1, n = this._getKey(this._array[r]);
      if (n > t) i = r - 1;
      else if (n < t) e = r + 1;
      else {
        for (; r > 0 && this._getKey(this._array[r - 1]) === t; ) r--;
        return r;
      }
    }
    return e;
  }
};
var Us = 0;
var yl = 0;
var Tn = class extends D {
  constructor() {
    super();
    this._decorations = new En((e) => e?.marker.line);
    this._onDecorationRegistered = this._register(new v());
    this.onDecorationRegistered = this._onDecorationRegistered.event;
    this._onDecorationRemoved = this._register(new v());
    this.onDecorationRemoved = this._onDecorationRemoved.event;
    this._register(C(() => this.reset()));
  }
  get decorations() {
    return this._decorations.values();
  }
  registerDecoration(e) {
    if (e.marker.isDisposed) return;
    let i = new Ks(e);
    if (i) {
      let r = i.marker.onDispose(() => i.dispose()), n = i.onDispose(() => {
        n.dispose(), i && (this._decorations.delete(i) && this._onDecorationRemoved.fire(i), r.dispose());
      });
      this._decorations.insert(i), this._onDecorationRegistered.fire(i);
    }
    return i;
  }
  reset() {
    for (let e of this._decorations.values()) e.dispose();
    this._decorations.clear();
  }
  *getDecorationsAtCell(e, i, r) {
    let n = 0, o2 = 0;
    for (let l of this._decorations.getKeyIterator(i)) n = l.options.x ?? 0, o2 = n + (l.options.width ?? 1), e >= n && e < o2 && (!r || (l.options.layer ?? "bottom") === r) && (yield l);
  }
  forEachDecorationAtCell(e, i, r, n) {
    this._decorations.forEachByKey(i, (o2) => {
      Us = o2.options.x ?? 0, yl = Us + (o2.options.width ?? 1), e >= Us && e < yl && (!r || (o2.options.layer ?? "bottom") === r) && n(o2);
    });
  }
};
var Ks = class extends Ee {
  constructor(e) {
    super();
    this.options = e;
    this.onRenderEmitter = this.add(new v());
    this.onRender = this.onRenderEmitter.event;
    this._onDispose = this.add(new v());
    this.onDispose = this._onDispose.event;
    this._cachedBg = null;
    this._cachedFg = null;
    this.marker = e.marker, this.options.overviewRulerOptions && !this.options.overviewRulerOptions.position && (this.options.overviewRulerOptions.position = "full");
  }
  get backgroundColorRGB() {
    return this._cachedBg === null && (this.options.backgroundColor ? this._cachedBg = z.toColor(this.options.backgroundColor) : this._cachedBg = void 0), this._cachedBg;
  }
  get foregroundColorRGB() {
    return this._cachedFg === null && (this.options.foregroundColor ? this._cachedFg = z.toColor(this.options.foregroundColor) : this._cachedFg = void 0), this._cachedFg;
  }
  dispose() {
    this._onDispose.fire(), super.dispose();
  }
};
var Sc = 1e3;
var In = class {
  constructor(t, e = Sc) {
    this._renderCallback = t;
    this._debounceThresholdMS = e;
    this._lastRefreshMs = 0;
    this._additionalRefreshRequested = false;
  }
  dispose() {
    this._refreshTimeoutID && clearTimeout(this._refreshTimeoutID);
  }
  refresh(t, e, i) {
    this._rowCount = i, t = t !== void 0 ? t : 0, e = e !== void 0 ? e : this._rowCount - 1, this._rowStart = this._rowStart !== void 0 ? Math.min(this._rowStart, t) : t, this._rowEnd = this._rowEnd !== void 0 ? Math.max(this._rowEnd, e) : e;
    let r = performance.now();
    if (r - this._lastRefreshMs >= this._debounceThresholdMS) this._lastRefreshMs = r, this._innerRefresh();
    else if (!this._additionalRefreshRequested) {
      let n = r - this._lastRefreshMs, o2 = this._debounceThresholdMS - n;
      this._additionalRefreshRequested = true, this._refreshTimeoutID = window.setTimeout(() => {
        this._lastRefreshMs = performance.now(), this._innerRefresh(), this._additionalRefreshRequested = false, this._refreshTimeoutID = void 0;
      }, o2);
    }
  }
  _innerRefresh() {
    if (this._rowStart === void 0 || this._rowEnd === void 0 || this._rowCount === void 0) return;
    let t = Math.max(this._rowStart, 0), e = Math.min(this._rowEnd, this._rowCount - 1);
    this._rowStart = void 0, this._rowEnd = void 0, this._renderCallback(t, e);
  }
};
var xl = 20;
var wl = false;
var Tt = class extends D {
  constructor(e, i, r, n) {
    super();
    this._terminal = e;
    this._coreBrowserService = r;
    this._renderService = n;
    this._rowColumns = /* @__PURE__ */ new WeakMap();
    this._liveRegionLineCount = 0;
    this._charsToConsume = [];
    this._charsToAnnounce = "";
    let o2 = this._coreBrowserService.mainDocument;
    this._accessibilityContainer = o2.createElement("div"), this._accessibilityContainer.classList.add("xterm-accessibility"), this._rowContainer = o2.createElement("div"), this._rowContainer.setAttribute("role", "list"), this._rowContainer.classList.add("xterm-accessibility-tree"), this._rowElements = [];
    for (let l = 0; l < this._terminal.rows; l++) this._rowElements[l] = this._createAccessibilityTreeNode(), this._rowContainer.appendChild(this._rowElements[l]);
    if (this._topBoundaryFocusListener = (l) => this._handleBoundaryFocus(l, 0), this._bottomBoundaryFocusListener = (l) => this._handleBoundaryFocus(l, 1), this._rowElements[0].addEventListener("focus", this._topBoundaryFocusListener), this._rowElements[this._rowElements.length - 1].addEventListener("focus", this._bottomBoundaryFocusListener), this._accessibilityContainer.appendChild(this._rowContainer), this._liveRegion = o2.createElement("div"), this._liveRegion.classList.add("live-region"), this._liveRegion.setAttribute("aria-live", "assertive"), this._accessibilityContainer.appendChild(this._liveRegion), this._liveRegionDebouncer = this._register(new In(this._renderRows.bind(this))), !this._terminal.element) throw new Error("Cannot enable accessibility before Terminal.open");
    wl ? (this._accessibilityContainer.classList.add("debug"), this._rowContainer.classList.add("debug"), this._debugRootContainer = o2.createElement("div"), this._debugRootContainer.classList.add("xterm"), this._debugRootContainer.appendChild(o2.createTextNode("------start a11y------")), this._debugRootContainer.appendChild(this._accessibilityContainer), this._debugRootContainer.appendChild(o2.createTextNode("------end a11y------")), this._terminal.element.insertAdjacentElement("afterend", this._debugRootContainer)) : this._terminal.element.insertAdjacentElement("afterbegin", this._accessibilityContainer), this._register(this._terminal.onResize((l) => this._handleResize(l.rows))), this._register(this._terminal.onRender((l) => this._refreshRows(l.start, l.end))), this._register(this._terminal.onScroll(() => this._refreshRows())), this._register(this._terminal.onA11yChar((l) => this._handleChar(l))), this._register(this._terminal.onLineFeed(() => this._handleChar(`
`))), this._register(this._terminal.onA11yTab((l) => this._handleTab(l))), this._register(this._terminal.onKey((l) => this._handleKey(l.key))), this._register(this._terminal.onBlur(() => this._clearLiveRegion())), this._register(this._renderService.onDimensionsChange(() => this._refreshRowsDimensions())), this._register(L(o2, "selectionchange", () => this._handleSelectionChange())), this._register(this._coreBrowserService.onDprChange(() => this._refreshRowsDimensions())), this._refreshRowsDimensions(), this._refreshRows(), this._register(C(() => {
      wl ? this._debugRootContainer.remove() : this._accessibilityContainer.remove(), this._rowElements.length = 0;
    }));
  }
  _handleTab(e) {
    for (let i = 0; i < e; i++) this._handleChar(" ");
  }
  _handleChar(e) {
    this._liveRegionLineCount < xl + 1 && (this._charsToConsume.length > 0 ? this._charsToConsume.shift() !== e && (this._charsToAnnounce += e) : this._charsToAnnounce += e, e === `
` && (this._liveRegionLineCount++, this._liveRegionLineCount === xl + 1 && (this._liveRegion.textContent += _i.get())));
  }
  _clearLiveRegion() {
    this._liveRegion.textContent = "", this._liveRegionLineCount = 0;
  }
  _handleKey(e) {
    this._clearLiveRegion(), /\p{Control}/u.test(e) || this._charsToConsume.push(e);
  }
  _refreshRows(e, i) {
    this._liveRegionDebouncer.refresh(e, i, this._terminal.rows);
  }
  _renderRows(e, i) {
    let r = this._terminal.buffer, n = r.lines.length.toString();
    for (let o2 = e; o2 <= i; o2++) {
      let l = r.lines.get(r.ydisp + o2), a = [], u = l?.translateToString(true, void 0, void 0, a) || "", h2 = (r.ydisp + o2 + 1).toString(), c = this._rowElements[o2];
      c && (u.length === 0 ? (c.textContent = "\xA0", this._rowColumns.set(c, [0, 1])) : (c.textContent = u, this._rowColumns.set(c, a)), c.setAttribute("aria-posinset", h2), c.setAttribute("aria-setsize", n), this._alignRowWidth(c));
    }
    this._announceCharacters();
  }
  _announceCharacters() {
    this._charsToAnnounce.length !== 0 && (this._liveRegion.textContent += this._charsToAnnounce, this._charsToAnnounce = "");
  }
  _handleBoundaryFocus(e, i) {
    let r = e.target, n = this._rowElements[i === 0 ? 1 : this._rowElements.length - 2], o2 = r.getAttribute("aria-posinset"), l = i === 0 ? "1" : `${this._terminal.buffer.lines.length}`;
    if (o2 === l || e.relatedTarget !== n) return;
    let a, u;
    if (i === 0 ? (a = r, u = this._rowElements.pop(), this._rowContainer.removeChild(u)) : (a = this._rowElements.shift(), u = r, this._rowContainer.removeChild(a)), a.removeEventListener("focus", this._topBoundaryFocusListener), u.removeEventListener("focus", this._bottomBoundaryFocusListener), i === 0) {
      let h2 = this._createAccessibilityTreeNode();
      this._rowElements.unshift(h2), this._rowContainer.insertAdjacentElement("afterbegin", h2);
    } else {
      let h2 = this._createAccessibilityTreeNode();
      this._rowElements.push(h2), this._rowContainer.appendChild(h2);
    }
    this._rowElements[0].addEventListener("focus", this._topBoundaryFocusListener), this._rowElements[this._rowElements.length - 1].addEventListener("focus", this._bottomBoundaryFocusListener), this._terminal.scrollLines(i === 0 ? -1 : 1), this._rowElements[i === 0 ? 1 : this._rowElements.length - 2].focus(), e.preventDefault(), e.stopImmediatePropagation();
  }
  _handleSelectionChange() {
    if (this._rowElements.length === 0) return;
    let e = this._coreBrowserService.mainDocument.getSelection();
    if (!e) return;
    if (e.isCollapsed) {
      this._rowContainer.contains(e.anchorNode) && this._terminal.clearSelection();
      return;
    }
    if (!e.anchorNode || !e.focusNode) {
      console.error("anchorNode and/or focusNode are null");
      return;
    }
    let i = { node: e.anchorNode, offset: e.anchorOffset }, r = { node: e.focusNode, offset: e.focusOffset };
    if ((i.node.compareDocumentPosition(r.node) & Node.DOCUMENT_POSITION_PRECEDING || i.node === r.node && i.offset > r.offset) && ([i, r] = [r, i]), i.node.compareDocumentPosition(this._rowElements[0]) & (Node.DOCUMENT_POSITION_CONTAINED_BY | Node.DOCUMENT_POSITION_FOLLOWING) && (i = { node: this._rowElements[0].childNodes[0], offset: 0 }), !this._rowContainer.contains(i.node)) return;
    let n = this._rowElements.slice(-1)[0];
    if (r.node.compareDocumentPosition(n) & (Node.DOCUMENT_POSITION_CONTAINED_BY | Node.DOCUMENT_POSITION_PRECEDING) && (r = { node: n, offset: n.textContent?.length ?? 0 }), !this._rowContainer.contains(r.node)) return;
    let o2 = ({ node: u, offset: h2 }) => {
      let c = u instanceof Text ? u.parentNode : u, d = parseInt(c?.getAttribute("aria-posinset"), 10) - 1;
      if (isNaN(d)) return console.warn("row is invalid. Race condition?"), null;
      let _2 = this._rowColumns.get(c);
      if (!_2) return console.warn("columns is null. Race condition?"), null;
      let p = h2 < _2.length ? _2[h2] : _2.slice(-1)[0] + 1;
      return p >= this._terminal.cols && (++d, p = 0), { row: d, column: p };
    }, l = o2(i), a = o2(r);
    if (!(!l || !a)) {
      if (l.row > a.row || l.row === a.row && l.column >= a.column) throw new Error("invalid range");
      this._terminal.select(l.column, l.row, (a.row - l.row) * this._terminal.cols - l.column + a.column);
    }
  }
  _handleResize(e) {
    this._rowElements[this._rowElements.length - 1].removeEventListener("focus", this._bottomBoundaryFocusListener);
    for (let i = this._rowContainer.children.length; i < this._terminal.rows; i++) this._rowElements[i] = this._createAccessibilityTreeNode(), this._rowContainer.appendChild(this._rowElements[i]);
    for (; this._rowElements.length > e; ) this._rowContainer.removeChild(this._rowElements.pop());
    this._rowElements[this._rowElements.length - 1].addEventListener("focus", this._bottomBoundaryFocusListener), this._refreshRowsDimensions();
  }
  _createAccessibilityTreeNode() {
    let e = this._coreBrowserService.mainDocument.createElement("div");
    return e.setAttribute("role", "listitem"), e.tabIndex = -1, this._refreshRowDimensions(e), e;
  }
  _refreshRowsDimensions() {
    if (this._renderService.dimensions.css.cell.height) {
      Object.assign(this._accessibilityContainer.style, { width: `${this._renderService.dimensions.css.canvas.width}px`, fontSize: `${this._terminal.options.fontSize}px` }), this._rowElements.length !== this._terminal.rows && this._handleResize(this._terminal.rows);
      for (let e = 0; e < this._terminal.rows; e++) this._refreshRowDimensions(this._rowElements[e]), this._alignRowWidth(this._rowElements[e]);
    }
  }
  _refreshRowDimensions(e) {
    e.style.height = `${this._renderService.dimensions.css.cell.height}px`;
  }
  _alignRowWidth(e) {
    e.style.transform = "";
    let i = e.getBoundingClientRect().width, r = this._rowColumns.get(e)?.slice(-1)?.[0];
    if (!r) return;
    let n = r * this._renderService.dimensions.css.cell.width;
    e.style.transform = `scaleX(${n / i})`;
  }
};
Tt = M([S(1, xt), S(2, ae), S(3, ce)], Tt);
var hi = class extends D {
  constructor(e, i, r, n, o2) {
    super();
    this._element = e;
    this._mouseService = i;
    this._renderService = r;
    this._bufferService = n;
    this._linkProviderService = o2;
    this._linkCacheDisposables = [];
    this._isMouseOut = true;
    this._wasResized = false;
    this._activeLine = -1;
    this._onShowLinkUnderline = this._register(new v());
    this.onShowLinkUnderline = this._onShowLinkUnderline.event;
    this._onHideLinkUnderline = this._register(new v());
    this.onHideLinkUnderline = this._onHideLinkUnderline.event;
    this._register(C(() => {
      Ne(this._linkCacheDisposables), this._linkCacheDisposables.length = 0, this._lastMouseEvent = void 0, this._activeProviderReplies?.clear();
    })), this._register(this._bufferService.onResize(() => {
      this._clearCurrentLink(), this._wasResized = true;
    })), this._register(L(this._element, "mouseleave", () => {
      this._isMouseOut = true, this._clearCurrentLink();
    })), this._register(L(this._element, "mousemove", this._handleMouseMove.bind(this))), this._register(L(this._element, "mousedown", this._handleMouseDown.bind(this))), this._register(L(this._element, "mouseup", this._handleMouseUp.bind(this)));
  }
  get currentLink() {
    return this._currentLink;
  }
  _handleMouseMove(e) {
    this._lastMouseEvent = e;
    let i = this._positionFromMouseEvent(e, this._element, this._mouseService);
    if (!i) return;
    this._isMouseOut = false;
    let r = e.composedPath();
    for (let n = 0; n < r.length; n++) {
      let o2 = r[n];
      if (o2.classList.contains("xterm")) break;
      if (o2.classList.contains("xterm-hover")) return;
    }
    (!this._lastBufferCell || i.x !== this._lastBufferCell.x || i.y !== this._lastBufferCell.y) && (this._handleHover(i), this._lastBufferCell = i);
  }
  _handleHover(e) {
    if (this._activeLine !== e.y || this._wasResized) {
      this._clearCurrentLink(), this._askForLink(e, false), this._wasResized = false;
      return;
    }
    this._currentLink && this._linkAtPosition(this._currentLink.link, e) || (this._clearCurrentLink(), this._askForLink(e, true));
  }
  _askForLink(e, i) {
    (!this._activeProviderReplies || !i) && (this._activeProviderReplies?.forEach((n) => {
      n?.forEach((o2) => {
        o2.link.dispose && o2.link.dispose();
      });
    }), this._activeProviderReplies = /* @__PURE__ */ new Map(), this._activeLine = e.y);
    let r = false;
    for (let [n, o2] of this._linkProviderService.linkProviders.entries()) i ? this._activeProviderReplies?.get(n) && (r = this._checkLinkProviderResult(n, e, r)) : o2.provideLinks(e.y, (l) => {
      if (this._isMouseOut) return;
      let a = l?.map((u) => ({ link: u }));
      this._activeProviderReplies?.set(n, a), r = this._checkLinkProviderResult(n, e, r), this._activeProviderReplies?.size === this._linkProviderService.linkProviders.length && this._removeIntersectingLinks(e.y, this._activeProviderReplies);
    });
  }
  _removeIntersectingLinks(e, i) {
    let r = /* @__PURE__ */ new Set();
    for (let n = 0; n < i.size; n++) {
      let o2 = i.get(n);
      if (o2) for (let l = 0; l < o2.length; l++) {
        let a = o2[l], u = a.link.range.start.y < e ? 0 : a.link.range.start.x, h2 = a.link.range.end.y > e ? this._bufferService.cols : a.link.range.end.x;
        for (let c = u; c <= h2; c++) {
          if (r.has(c)) {
            o2.splice(l--, 1);
            break;
          }
          r.add(c);
        }
      }
    }
  }
  _checkLinkProviderResult(e, i, r) {
    if (!this._activeProviderReplies) return r;
    let n = this._activeProviderReplies.get(e), o2 = false;
    for (let l = 0; l < e; l++) (!this._activeProviderReplies.has(l) || this._activeProviderReplies.get(l)) && (o2 = true);
    if (!o2 && n) {
      let l = n.find((a) => this._linkAtPosition(a.link, i));
      l && (r = true, this._handleNewLink(l));
    }
    if (this._activeProviderReplies.size === this._linkProviderService.linkProviders.length && !r) for (let l = 0; l < this._activeProviderReplies.size; l++) {
      let a = this._activeProviderReplies.get(l)?.find((u) => this._linkAtPosition(u.link, i));
      if (a) {
        r = true, this._handleNewLink(a);
        break;
      }
    }
    return r;
  }
  _handleMouseDown() {
    this._mouseDownLink = this._currentLink;
  }
  _handleMouseUp(e) {
    if (!this._currentLink) return;
    let i = this._positionFromMouseEvent(e, this._element, this._mouseService);
    i && this._mouseDownLink && Ec(this._mouseDownLink.link, this._currentLink.link) && this._linkAtPosition(this._currentLink.link, i) && this._currentLink.link.activate(e, this._currentLink.link.text);
  }
  _clearCurrentLink(e, i) {
    !this._currentLink || !this._lastMouseEvent || (!e || !i || this._currentLink.link.range.start.y >= e && this._currentLink.link.range.end.y <= i) && (this._linkLeave(this._element, this._currentLink.link, this._lastMouseEvent), this._currentLink = void 0, Ne(this._linkCacheDisposables), this._linkCacheDisposables.length = 0);
  }
  _handleNewLink(e) {
    if (!this._lastMouseEvent) return;
    let i = this._positionFromMouseEvent(this._lastMouseEvent, this._element, this._mouseService);
    i && this._linkAtPosition(e.link, i) && (this._currentLink = e, this._currentLink.state = { decorations: { underline: e.link.decorations === void 0 ? true : e.link.decorations.underline, pointerCursor: e.link.decorations === void 0 ? true : e.link.decorations.pointerCursor }, isHovered: true }, this._linkHover(this._element, e.link, this._lastMouseEvent), e.link.decorations = {}, Object.defineProperties(e.link.decorations, { pointerCursor: { get: () => this._currentLink?.state?.decorations.pointerCursor, set: (r) => {
      this._currentLink?.state && this._currentLink.state.decorations.pointerCursor !== r && (this._currentLink.state.decorations.pointerCursor = r, this._currentLink.state.isHovered && this._element.classList.toggle("xterm-cursor-pointer", r));
    } }, underline: { get: () => this._currentLink?.state?.decorations.underline, set: (r) => {
      this._currentLink?.state && this._currentLink?.state?.decorations.underline !== r && (this._currentLink.state.decorations.underline = r, this._currentLink.state.isHovered && this._fireUnderlineEvent(e.link, r));
    } } }), this._linkCacheDisposables.push(this._renderService.onRenderedViewportChange((r) => {
      if (!this._currentLink) return;
      let n = r.start === 0 ? 0 : r.start + 1 + this._bufferService.buffer.ydisp, o2 = this._bufferService.buffer.ydisp + 1 + r.end;
      if (this._currentLink.link.range.start.y >= n && this._currentLink.link.range.end.y <= o2 && (this._clearCurrentLink(n, o2), this._lastMouseEvent)) {
        let l = this._positionFromMouseEvent(this._lastMouseEvent, this._element, this._mouseService);
        l && this._askForLink(l, false);
      }
    })));
  }
  _linkHover(e, i, r) {
    this._currentLink?.state && (this._currentLink.state.isHovered = true, this._currentLink.state.decorations.underline && this._fireUnderlineEvent(i, true), this._currentLink.state.decorations.pointerCursor && e.classList.add("xterm-cursor-pointer")), i.hover && i.hover(r, i.text);
  }
  _fireUnderlineEvent(e, i) {
    let r = e.range, n = this._bufferService.buffer.ydisp, o2 = this._createLinkUnderlineEvent(r.start.x - 1, r.start.y - n - 1, r.end.x, r.end.y - n - 1, void 0);
    (i ? this._onShowLinkUnderline : this._onHideLinkUnderline).fire(o2);
  }
  _linkLeave(e, i, r) {
    this._currentLink?.state && (this._currentLink.state.isHovered = false, this._currentLink.state.decorations.underline && this._fireUnderlineEvent(i, false), this._currentLink.state.decorations.pointerCursor && e.classList.remove("xterm-cursor-pointer")), i.leave && i.leave(r, i.text);
  }
  _linkAtPosition(e, i) {
    let r = e.range.start.y * this._bufferService.cols + e.range.start.x, n = e.range.end.y * this._bufferService.cols + e.range.end.x, o2 = i.y * this._bufferService.cols + i.x;
    return r <= o2 && o2 <= n;
  }
  _positionFromMouseEvent(e, i, r) {
    let n = r.getCoords(e, i, this._bufferService.cols, this._bufferService.rows);
    if (n) return { x: n[0], y: n[1] + this._bufferService.buffer.ydisp };
  }
  _createLinkUnderlineEvent(e, i, r, n, o2) {
    return { x1: e, y1: i, x2: r, y2: n, cols: this._bufferService.cols, fg: o2 };
  }
};
hi = M([S(1, Dt), S(2, ce), S(3, F), S(4, lr)], hi);
function Ec(s15, t) {
  return s15.text === t.text && s15.range.start.x === t.range.start.x && s15.range.start.y === t.range.start.y && s15.range.end.x === t.range.end.x && s15.range.end.y === t.range.end.y;
}
var yn = class extends Sn {
  constructor(e = {}) {
    super(e);
    this._linkifier = this._register(new ye());
    this.browser = tn;
    this._keyDownHandled = false;
    this._keyDownSeen = false;
    this._keyPressHandled = false;
    this._unprocessedDeadKey = false;
    this._accessibilityManager = this._register(new ye());
    this._onCursorMove = this._register(new v());
    this.onCursorMove = this._onCursorMove.event;
    this._onKey = this._register(new v());
    this.onKey = this._onKey.event;
    this._onRender = this._register(new v());
    this.onRender = this._onRender.event;
    this._onSelectionChange = this._register(new v());
    this.onSelectionChange = this._onSelectionChange.event;
    this._onTitleChange = this._register(new v());
    this.onTitleChange = this._onTitleChange.event;
    this._onBell = this._register(new v());
    this.onBell = this._onBell.event;
    this._onFocus = this._register(new v());
    this._onBlur = this._register(new v());
    this._onA11yCharEmitter = this._register(new v());
    this._onA11yTabEmitter = this._register(new v());
    this._onWillOpen = this._register(new v());
    this._setup(), this._decorationService = this._instantiationService.createInstance(Tn), this._instantiationService.setService(Be, this._decorationService), this._linkProviderService = this._instantiationService.createInstance(Qr), this._instantiationService.setService(lr, this._linkProviderService), this._linkProviderService.registerLinkProvider(this._instantiationService.createInstance(wt)), this._register(this._inputHandler.onRequestBell(() => this._onBell.fire())), this._register(this._inputHandler.onRequestRefreshRows((i) => this.refresh(i?.start ?? 0, i?.end ?? this.rows - 1))), this._register(this._inputHandler.onRequestSendFocus(() => this._reportFocus())), this._register(this._inputHandler.onRequestReset(() => this.reset())), this._register(this._inputHandler.onRequestWindowsOptionsReport((i) => this._reportWindowsOptions(i))), this._register(this._inputHandler.onColor((i) => this._handleColorEvent(i))), this._register($.forward(this._inputHandler.onCursorMove, this._onCursorMove)), this._register($.forward(this._inputHandler.onTitleChange, this._onTitleChange)), this._register($.forward(this._inputHandler.onA11yChar, this._onA11yCharEmitter)), this._register($.forward(this._inputHandler.onA11yTab, this._onA11yTabEmitter)), this._register(this._bufferService.onResize((i) => this._afterResize(i.cols, i.rows))), this._register(C(() => {
      this._customKeyEventHandler = void 0, this.element?.parentNode?.removeChild(this.element);
    }));
  }
  get linkifier() {
    return this._linkifier.value;
  }
  get onFocus() {
    return this._onFocus.event;
  }
  get onBlur() {
    return this._onBlur.event;
  }
  get onA11yChar() {
    return this._onA11yCharEmitter.event;
  }
  get onA11yTab() {
    return this._onA11yTabEmitter.event;
  }
  get onWillOpen() {
    return this._onWillOpen.event;
  }
  _handleColorEvent(e) {
    if (this._themeService) for (let i of e) {
      let r, n = "";
      switch (i.index) {
        case 256:
          r = "foreground", n = "10";
          break;
        case 257:
          r = "background", n = "11";
          break;
        case 258:
          r = "cursor", n = "12";
          break;
        default:
          r = "ansi", n = "4;" + i.index;
      }
      switch (i.type) {
        case 0:
          let o2 = U.toColorRGB(r === "ansi" ? this._themeService.colors.ansi[i.index] : this._themeService.colors[r]);
          this.coreService.triggerDataEvent(`${b.ESC}]${n};${ml(o2)}${fs.ST}`);
          break;
        case 1:
          if (r === "ansi") this._themeService.modifyColors((l) => l.ansi[i.index] = j.toColor(...i.color));
          else {
            let l = r;
            this._themeService.modifyColors((a) => a[l] = j.toColor(...i.color));
          }
          break;
        case 2:
          this._themeService.restoreColor(i.index);
          break;
      }
    }
  }
  _setup() {
    super._setup(), this._customKeyEventHandler = void 0;
  }
  get buffer() {
    return this.buffers.active;
  }
  focus() {
    this.textarea && this.textarea.focus({ preventScroll: true });
  }
  _handleScreenReaderModeOptionChange(e) {
    e ? !this._accessibilityManager.value && this._renderService && (this._accessibilityManager.value = this._instantiationService.createInstance(Tt, this)) : this._accessibilityManager.clear();
  }
  _handleTextAreaFocus(e) {
    this.coreService.decPrivateModes.sendFocus && this.coreService.triggerDataEvent(b.ESC + "[I"), this.element.classList.add("focus"), this._showCursor(), this._onFocus.fire();
  }
  blur() {
    return this.textarea?.blur();
  }
  _handleTextAreaBlur() {
    this.textarea.value = "", this.refresh(this.buffer.y, this.buffer.y), this.coreService.decPrivateModes.sendFocus && this.coreService.triggerDataEvent(b.ESC + "[O"), this.element.classList.remove("focus"), this._onBlur.fire();
  }
  _syncTextArea() {
    if (!this.textarea || !this.buffer.isCursorInViewport || this._compositionHelper.isComposing || !this._renderService) return;
    let e = this.buffer.ybase + this.buffer.y, i = this.buffer.lines.get(e);
    if (!i) return;
    let r = Math.min(this.buffer.x, this.cols - 1), n = this._renderService.dimensions.css.cell.height, o2 = i.getWidth(r), l = this._renderService.dimensions.css.cell.width * o2, a = this.buffer.y * this._renderService.dimensions.css.cell.height, u = r * this._renderService.dimensions.css.cell.width;
    this.textarea.style.left = u + "px", this.textarea.style.top = a + "px", this.textarea.style.width = l + "px", this.textarea.style.height = n + "px", this.textarea.style.lineHeight = n + "px", this.textarea.style.zIndex = "-5";
  }
  _initGlobal() {
    this._bindKeys(), this._register(L(this.element, "copy", (i) => {
      this.hasSelection() && Vs(i, this._selectionService);
    }));
    let e = (i) => qs(i, this.textarea, this.coreService, this.optionsService);
    this._register(L(this.textarea, "paste", e)), this._register(L(this.element, "paste", e)), Ss ? this._register(L(this.element, "mousedown", (i) => {
      i.button === 2 && Pn(i, this.textarea, this.screenElement, this._selectionService, this.options.rightClickSelectsWord);
    })) : this._register(L(this.element, "contextmenu", (i) => {
      Pn(i, this.textarea, this.screenElement, this._selectionService, this.options.rightClickSelectsWord);
    })), Bi && this._register(L(this.element, "auxclick", (i) => {
      i.button === 1 && Mn(i, this.textarea, this.screenElement);
    }));
  }
  _bindKeys() {
    this._register(L(this.textarea, "keyup", (e) => this._keyUp(e), true)), this._register(L(this.textarea, "keydown", (e) => this._keyDown(e), true)), this._register(L(this.textarea, "keypress", (e) => this._keyPress(e), true)), this._register(L(this.textarea, "compositionstart", () => this._compositionHelper.compositionstart())), this._register(L(this.textarea, "compositionupdate", (e) => this._compositionHelper.compositionupdate(e))), this._register(L(this.textarea, "compositionend", () => this._compositionHelper.compositionend())), this._register(L(this.textarea, "input", (e) => this._inputEvent(e), true)), this._register(this.onRender(() => this._compositionHelper.updateCompositionElements()));
  }
  open(e) {
    if (!e) throw new Error("Terminal requires a parent element.");
    if (e.isConnected || this._logService.debug("Terminal.open was called on an element that was not attached to the DOM"), this.element?.ownerDocument.defaultView && this._coreBrowserService) {
      this.element.ownerDocument.defaultView !== this._coreBrowserService.window && (this._coreBrowserService.window = this.element.ownerDocument.defaultView);
      return;
    }
    this._document = e.ownerDocument, this.options.documentOverride && this.options.documentOverride instanceof Document && (this._document = this.optionsService.rawOptions.documentOverride), this.element = this._document.createElement("div"), this.element.dir = "ltr", this.element.classList.add("terminal"), this.element.classList.add("xterm"), e.appendChild(this.element);
    let i = this._document.createDocumentFragment();
    this._viewportElement = this._document.createElement("div"), this._viewportElement.classList.add("xterm-viewport"), i.appendChild(this._viewportElement), this.screenElement = this._document.createElement("div"), this.screenElement.classList.add("xterm-screen"), this._register(L(this.screenElement, "mousemove", (o2) => this.updateCursorStyle(o2))), this._helperContainer = this._document.createElement("div"), this._helperContainer.classList.add("xterm-helpers"), this.screenElement.appendChild(this._helperContainer), i.appendChild(this.screenElement);
    let r = this.textarea = this._document.createElement("textarea");
    this.textarea.classList.add("xterm-helper-textarea"), this.textarea.setAttribute("aria-label", mi.get()), Ts || this.textarea.setAttribute("aria-multiline", "false"), this.textarea.setAttribute("autocorrect", "off"), this.textarea.setAttribute("autocapitalize", "off"), this.textarea.setAttribute("spellcheck", "false"), this.textarea.tabIndex = 0, this._register(this.optionsService.onSpecificOptionChange("disableStdin", () => r.readOnly = this.optionsService.rawOptions.disableStdin)), this.textarea.readOnly = this.optionsService.rawOptions.disableStdin, this._coreBrowserService = this._register(this._instantiationService.createInstance(Jr, this.textarea, e.ownerDocument.defaultView ?? window, this._document ?? typeof window < "u" ? window.document : null)), this._instantiationService.setService(ae, this._coreBrowserService), this._register(L(this.textarea, "focus", (o2) => this._handleTextAreaFocus(o2))), this._register(L(this.textarea, "blur", () => this._handleTextAreaBlur())), this._helperContainer.appendChild(this.textarea), this._charSizeService = this._instantiationService.createInstance(jt, this._document, this._helperContainer), this._instantiationService.setService(nt, this._charSizeService), this._themeService = this._instantiationService.createInstance(ti), this._instantiationService.setService(Re, this._themeService), this._characterJoinerService = this._instantiationService.createInstance(ct), this._instantiationService.setService(or, this._characterJoinerService), this._renderService = this._register(this._instantiationService.createInstance(Qt, this.rows, this.screenElement)), this._instantiationService.setService(ce, this._renderService), this._register(this._renderService.onRenderedViewportChange((o2) => this._onRender.fire(o2))), this.onResize((o2) => this._renderService.resize(o2.cols, o2.rows)), this._compositionView = this._document.createElement("div"), this._compositionView.classList.add("composition-view"), this._compositionHelper = this._instantiationService.createInstance($t, this.textarea, this._compositionView), this._helperContainer.appendChild(this._compositionView), this._mouseService = this._instantiationService.createInstance(Xt), this._instantiationService.setService(Dt, this._mouseService);
    let n = this._linkifier.value = this._register(this._instantiationService.createInstance(hi, this.screenElement));
    this.element.appendChild(i);
    try {
      this._onWillOpen.fire(this.element);
    } catch {
    }
    this._renderService.hasRenderer() || this._renderService.setRenderer(this._createRenderer()), this._register(this.onCursorMove(() => {
      this._renderService.handleCursorMove(), this._syncTextArea();
    })), this._register(this.onResize(() => this._renderService.handleResize(this.cols, this.rows))), this._register(this.onBlur(() => this._renderService.handleBlur())), this._register(this.onFocus(() => this._renderService.handleFocus())), this._viewport = this._register(this._instantiationService.createInstance(zt, this.element, this.screenElement)), this._register(this._viewport.onRequestScrollLines((o2) => {
      super.scrollLines(o2, false), this.refresh(0, this.rows - 1);
    })), this._selectionService = this._register(this._instantiationService.createInstance(ei, this.element, this.screenElement, n)), this._instantiationService.setService(Qs, this._selectionService), this._register(this._selectionService.onRequestScrollLines((o2) => this.scrollLines(o2.amount, o2.suppressScrollEvent))), this._register(this._selectionService.onSelectionChange(() => this._onSelectionChange.fire())), this._register(this._selectionService.onRequestRedraw((o2) => this._renderService.handleSelectionChanged(o2.start, o2.end, o2.columnSelectMode))), this._register(this._selectionService.onLinuxMouseSelection((o2) => {
      this.textarea.value = o2, this.textarea.focus(), this.textarea.select();
    })), this._register($.any(this._onScroll.event, this._inputHandler.onScroll)(() => {
      this._selectionService.refresh(), this._viewport?.queueSync();
    })), this._register(this._instantiationService.createInstance(Gt, this.screenElement)), this._register(L(this.element, "mousedown", (o2) => this._selectionService.handleMouseDown(o2))), this.coreMouseService.areMouseEventsActive ? (this._selectionService.disable(), this.element.classList.add("enable-mouse-events")) : this._selectionService.enable(), this.options.screenReaderMode && (this._accessibilityManager.value = this._instantiationService.createInstance(Tt, this)), this._register(this.optionsService.onSpecificOptionChange("screenReaderMode", (o2) => this._handleScreenReaderModeOptionChange(o2))), this.options.overviewRuler.width && (this._overviewRulerRenderer = this._register(this._instantiationService.createInstance(bt, this._viewportElement, this.screenElement))), this.optionsService.onSpecificOptionChange("overviewRuler", (o2) => {
      !this._overviewRulerRenderer && o2 && this._viewportElement && this.screenElement && (this._overviewRulerRenderer = this._register(this._instantiationService.createInstance(bt, this._viewportElement, this.screenElement)));
    }), this._charSizeService.measure(), this.refresh(0, this.rows - 1), this._initGlobal(), this.bindMouse();
  }
  _createRenderer() {
    return this._instantiationService.createInstance(Yt, this, this._document, this.element, this.screenElement, this._viewportElement, this._helperContainer, this.linkifier);
  }
  bindMouse() {
    let e = this, i = this.element;
    function r(l) {
      let a = e._mouseService.getMouseReportCoords(l, e.screenElement);
      if (!a) return false;
      let u, h2;
      switch (l.overrideType || l.type) {
        case "mousemove":
          h2 = 32, l.buttons === void 0 ? (u = 3, l.button !== void 0 && (u = l.button < 3 ? l.button : 3)) : u = l.buttons & 1 ? 0 : l.buttons & 4 ? 1 : l.buttons & 2 ? 2 : 3;
          break;
        case "mouseup":
          h2 = 0, u = l.button < 3 ? l.button : 3;
          break;
        case "mousedown":
          h2 = 1, u = l.button < 3 ? l.button : 3;
          break;
        case "wheel":
          if (e._customWheelEventHandler && e._customWheelEventHandler(l) === false) return false;
          let c = l.deltaY;
          if (c === 0 || e.coreMouseService.consumeWheelEvent(l, e._renderService?.dimensions?.device?.cell?.height, e._coreBrowserService?.dpr) === 0) return false;
          h2 = c < 0 ? 0 : 1, u = 4;
          break;
        default:
          return false;
      }
      return h2 === void 0 || u === void 0 || u > 4 ? false : e.coreMouseService.triggerMouseEvent({ col: a.col, row: a.row, x: a.x, y: a.y, button: u, action: h2, ctrl: l.ctrlKey, alt: l.altKey, shift: l.shiftKey });
    }
    let n = { mouseup: null, wheel: null, mousedrag: null, mousemove: null }, o2 = { mouseup: (l) => (r(l), l.buttons || (this._document.removeEventListener("mouseup", n.mouseup), n.mousedrag && this._document.removeEventListener("mousemove", n.mousedrag)), this.cancel(l)), wheel: (l) => (r(l), this.cancel(l, true)), mousedrag: (l) => {
      l.buttons && r(l);
    }, mousemove: (l) => {
      l.buttons || r(l);
    } };
    this._register(this.coreMouseService.onProtocolChange((l) => {
      l ? (this.optionsService.rawOptions.logLevel === "debug" && this._logService.debug("Binding to mouse events:", this.coreMouseService.explainEvents(l)), this.element.classList.add("enable-mouse-events"), this._selectionService.disable()) : (this._logService.debug("Unbinding from mouse events."), this.element.classList.remove("enable-mouse-events"), this._selectionService.enable()), l & 8 ? n.mousemove || (i.addEventListener("mousemove", o2.mousemove), n.mousemove = o2.mousemove) : (i.removeEventListener("mousemove", n.mousemove), n.mousemove = null), l & 16 ? n.wheel || (i.addEventListener("wheel", o2.wheel, { passive: false }), n.wheel = o2.wheel) : (i.removeEventListener("wheel", n.wheel), n.wheel = null), l & 2 ? n.mouseup || (n.mouseup = o2.mouseup) : (this._document.removeEventListener("mouseup", n.mouseup), n.mouseup = null), l & 4 ? n.mousedrag || (n.mousedrag = o2.mousedrag) : (this._document.removeEventListener("mousemove", n.mousedrag), n.mousedrag = null);
    })), this.coreMouseService.activeProtocol = this.coreMouseService.activeProtocol, this._register(L(i, "mousedown", (l) => {
      if (l.preventDefault(), this.focus(), !(!this.coreMouseService.areMouseEventsActive || this._selectionService.shouldForceSelection(l))) return r(l), n.mouseup && this._document.addEventListener("mouseup", n.mouseup), n.mousedrag && this._document.addEventListener("mousemove", n.mousedrag), this.cancel(l);
    })), this._register(L(i, "wheel", (l) => {
      if (!n.wheel) {
        if (this._customWheelEventHandler && this._customWheelEventHandler(l) === false) return false;
        if (!this.buffer.hasScrollback) {
          if (l.deltaY === 0) return false;
          if (e.coreMouseService.consumeWheelEvent(l, e._renderService?.dimensions?.device?.cell?.height, e._coreBrowserService?.dpr) === 0) return this.cancel(l, true);
          let h2 = b.ESC + (this.coreService.decPrivateModes.applicationCursorKeys ? "O" : "[") + (l.deltaY < 0 ? "A" : "B");
          return this.coreService.triggerDataEvent(h2, true), this.cancel(l, true);
        }
      }
    }, { passive: false }));
  }
  refresh(e, i) {
    this._renderService?.refreshRows(e, i);
  }
  updateCursorStyle(e) {
    this._selectionService?.shouldColumnSelect(e) ? this.element.classList.add("column-select") : this.element.classList.remove("column-select");
  }
  _showCursor() {
    this.coreService.isCursorInitialized || (this.coreService.isCursorInitialized = true, this.refresh(this.buffer.y, this.buffer.y));
  }
  scrollLines(e, i) {
    this._viewport ? this._viewport.scrollLines(e) : super.scrollLines(e, i), this.refresh(0, this.rows - 1);
  }
  scrollPages(e) {
    this.scrollLines(e * (this.rows - 1));
  }
  scrollToTop() {
    this.scrollLines(-this._bufferService.buffer.ydisp);
  }
  scrollToBottom(e) {
    e && this._viewport ? this._viewport.scrollToLine(this.buffer.ybase, true) : this.scrollLines(this._bufferService.buffer.ybase - this._bufferService.buffer.ydisp);
  }
  scrollToLine(e) {
    let i = e - this._bufferService.buffer.ydisp;
    i !== 0 && this.scrollLines(i);
  }
  paste(e) {
    Cn(e, this.textarea, this.coreService, this.optionsService);
  }
  attachCustomKeyEventHandler(e) {
    this._customKeyEventHandler = e;
  }
  attachCustomWheelEventHandler(e) {
    this._customWheelEventHandler = e;
  }
  registerLinkProvider(e) {
    return this._linkProviderService.registerLinkProvider(e);
  }
  registerCharacterJoiner(e) {
    if (!this._characterJoinerService) throw new Error("Terminal must be opened first");
    let i = this._characterJoinerService.register(e);
    return this.refresh(0, this.rows - 1), i;
  }
  deregisterCharacterJoiner(e) {
    if (!this._characterJoinerService) throw new Error("Terminal must be opened first");
    this._characterJoinerService.deregister(e) && this.refresh(0, this.rows - 1);
  }
  get markers() {
    return this.buffer.markers;
  }
  registerMarker(e) {
    return this.buffer.addMarker(this.buffer.ybase + this.buffer.y + e);
  }
  registerDecoration(e) {
    return this._decorationService.registerDecoration(e);
  }
  hasSelection() {
    return this._selectionService ? this._selectionService.hasSelection : false;
  }
  select(e, i, r) {
    this._selectionService.setSelection(e, i, r);
  }
  getSelection() {
    return this._selectionService ? this._selectionService.selectionText : "";
  }
  getSelectionPosition() {
    if (!(!this._selectionService || !this._selectionService.hasSelection)) return { start: { x: this._selectionService.selectionStart[0], y: this._selectionService.selectionStart[1] }, end: { x: this._selectionService.selectionEnd[0], y: this._selectionService.selectionEnd[1] } };
  }
  clearSelection() {
    this._selectionService?.clearSelection();
  }
  selectAll() {
    this._selectionService?.selectAll();
  }
  selectLines(e, i) {
    this._selectionService?.selectLines(e, i);
  }
  _keyDown(e) {
    if (this._keyDownHandled = false, this._keyDownSeen = true, this._customKeyEventHandler && this._customKeyEventHandler(e) === false) return false;
    let i = this.browser.isMac && this.options.macOptionIsMeta && e.altKey;
    if (!i && !this._compositionHelper.keydown(e)) return this.options.scrollOnUserInput && this.buffer.ybase !== this.buffer.ydisp && this.scrollToBottom(true), false;
    !i && (e.key === "Dead" || e.key === "AltGraph") && (this._unprocessedDeadKey = true);
    let r = Il(e, this.coreService.decPrivateModes.applicationCursorKeys, this.browser.isMac, this.options.macOptionIsMeta);
    if (this.updateCursorStyle(e), r.type === 3 || r.type === 2) {
      let n = this.rows - 1;
      return this.scrollLines(r.type === 2 ? -n : n), this.cancel(e, true);
    }
    if (r.type === 1 && this.selectAll(), this._isThirdLevelShift(this.browser, e) || (r.cancel && this.cancel(e, true), !r.key) || e.key && !e.ctrlKey && !e.altKey && !e.metaKey && e.key.length === 1 && e.key.charCodeAt(0) >= 65 && e.key.charCodeAt(0) <= 90) return true;
    if (this._unprocessedDeadKey) return this._unprocessedDeadKey = false, true;
    if ((r.key === b.ETX || r.key === b.CR) && (this.textarea.value = ""), this._onKey.fire({ key: r.key, domEvent: e }), this._showCursor(), this.coreService.triggerDataEvent(r.key, true), !this.optionsService.rawOptions.screenReaderMode || e.altKey || e.ctrlKey) return this.cancel(e, true);
    this._keyDownHandled = true;
  }
  _isThirdLevelShift(e, i) {
    let r = e.isMac && !this.options.macOptionIsMeta && i.altKey && !i.ctrlKey && !i.metaKey || e.isWindows && i.altKey && i.ctrlKey && !i.metaKey || e.isWindows && i.getModifierState("AltGraph");
    return i.type === "keypress" ? r : r && (!i.keyCode || i.keyCode > 47);
  }
  _keyUp(e) {
    this._keyDownSeen = false, !(this._customKeyEventHandler && this._customKeyEventHandler(e) === false) && (Tc(e) || this.focus(), this.updateCursorStyle(e), this._keyPressHandled = false);
  }
  _keyPress(e) {
    let i;
    if (this._keyPressHandled = false, this._keyDownHandled || this._customKeyEventHandler && this._customKeyEventHandler(e) === false) return false;
    if (this.cancel(e), e.charCode) i = e.charCode;
    else if (e.which === null || e.which === void 0) i = e.keyCode;
    else if (e.which !== 0 && e.charCode !== 0) i = e.which;
    else return false;
    return !i || (e.altKey || e.ctrlKey || e.metaKey) && !this._isThirdLevelShift(this.browser, e) ? false : (i = String.fromCharCode(i), this._onKey.fire({ key: i, domEvent: e }), this._showCursor(), this.coreService.triggerDataEvent(i, true), this._keyPressHandled = true, this._unprocessedDeadKey = false, true);
  }
  _inputEvent(e) {
    if (e.data && e.inputType === "insertText" && (!e.composed || !this._keyDownSeen) && !this.optionsService.rawOptions.screenReaderMode) {
      if (this._keyPressHandled) return false;
      this._unprocessedDeadKey = false;
      let i = e.data;
      return this.coreService.triggerDataEvent(i, true), this.cancel(e), true;
    }
    return false;
  }
  resize(e, i) {
    if (e === this.cols && i === this.rows) {
      this._charSizeService && !this._charSizeService.hasValidSize && this._charSizeService.measure();
      return;
    }
    super.resize(e, i);
  }
  _afterResize(e, i) {
    this._charSizeService?.measure();
  }
  clear() {
    if (!(this.buffer.ybase === 0 && this.buffer.y === 0)) {
      this.buffer.clearAllMarkers(), this.buffer.lines.set(0, this.buffer.lines.get(this.buffer.ybase + this.buffer.y)), this.buffer.lines.length = 1, this.buffer.ydisp = 0, this.buffer.ybase = 0, this.buffer.y = 0;
      for (let e = 1; e < this.rows; e++) this.buffer.lines.push(this.buffer.getBlankLine(X2));
      this._onScroll.fire({ position: this.buffer.ydisp }), this.refresh(0, this.rows - 1);
    }
  }
  reset() {
    this.options.rows = this.rows, this.options.cols = this.cols;
    let e = this._customKeyEventHandler;
    this._setup(), super.reset(), this._selectionService?.reset(), this._decorationService.reset(), this._customKeyEventHandler = e, this.refresh(0, this.rows - 1);
  }
  clearTextureAtlas() {
    this._renderService?.clearTextureAtlas();
  }
  _reportFocus() {
    this.element?.classList.contains("focus") ? this.coreService.triggerDataEvent(b.ESC + "[I") : this.coreService.triggerDataEvent(b.ESC + "[O");
  }
  _reportWindowsOptions(e) {
    if (this._renderService) switch (e) {
      case 0:
        let i = this._renderService.dimensions.css.canvas.width.toFixed(0), r = this._renderService.dimensions.css.canvas.height.toFixed(0);
        this.coreService.triggerDataEvent(`${b.ESC}[4;${r};${i}t`);
        break;
      case 1:
        let n = this._renderService.dimensions.css.cell.width.toFixed(0), o2 = this._renderService.dimensions.css.cell.height.toFixed(0);
        this.coreService.triggerDataEvent(`${b.ESC}[6;${o2};${n}t`);
        break;
    }
  }
  cancel(e, i) {
    if (!(!this.options.cancelEvents && !i)) return e.preventDefault(), e.stopPropagation(), false;
  }
};
function Tc(s15) {
  return s15.keyCode === 16 || s15.keyCode === 17 || s15.keyCode === 18;
}
var xn = class {
  constructor() {
    this._addons = [];
  }
  dispose() {
    for (let t = this._addons.length - 1; t >= 0; t--) this._addons[t].instance.dispose();
  }
  loadAddon(t, e) {
    let i = { instance: e, dispose: e.dispose, isDisposed: false };
    this._addons.push(i), e.dispose = () => this._wrappedAddonDispose(i), e.activate(t);
  }
  _wrappedAddonDispose(t) {
    if (t.isDisposed) return;
    let e = -1;
    for (let i = 0; i < this._addons.length; i++) if (this._addons[i] === t) {
      e = i;
      break;
    }
    if (e === -1) throw new Error("Could not dispose an addon that has not been loaded");
    t.isDisposed = true, t.dispose.apply(t.instance), this._addons.splice(e, 1);
  }
};
var wn = class {
  constructor(t) {
    this._line = t;
  }
  get isWrapped() {
    return this._line.isWrapped;
  }
  get length() {
    return this._line.length;
  }
  getCell(t, e) {
    if (!(t < 0 || t >= this._line.length)) return e ? (this._line.loadCell(t, e), e) : this._line.loadCell(t, new q());
  }
  translateToString(t, e, i) {
    return this._line.translateToString(t, e, i);
  }
};
var Ji = class {
  constructor(t, e) {
    this._buffer = t;
    this.type = e;
  }
  init(t) {
    return this._buffer = t, this;
  }
  get cursorY() {
    return this._buffer.y;
  }
  get cursorX() {
    return this._buffer.x;
  }
  get viewportY() {
    return this._buffer.ydisp;
  }
  get baseY() {
    return this._buffer.ybase;
  }
  get length() {
    return this._buffer.lines.length;
  }
  getLine(t) {
    let e = this._buffer.lines.get(t);
    if (e) return new wn(e);
  }
  getNullCell() {
    return new q();
  }
};
var Dn = class extends D {
  constructor(e) {
    super();
    this._core = e;
    this._onBufferChange = this._register(new v());
    this.onBufferChange = this._onBufferChange.event;
    this._normal = new Ji(this._core.buffers.normal, "normal"), this._alternate = new Ji(this._core.buffers.alt, "alternate"), this._core.buffers.onBufferActivate(() => this._onBufferChange.fire(this.active));
  }
  get active() {
    if (this._core.buffers.active === this._core.buffers.normal) return this.normal;
    if (this._core.buffers.active === this._core.buffers.alt) return this.alternate;
    throw new Error("Active buffer is neither normal nor alternate");
  }
  get normal() {
    return this._normal.init(this._core.buffers.normal);
  }
  get alternate() {
    return this._alternate.init(this._core.buffers.alt);
  }
};
var Rn = class {
  constructor(t) {
    this._core = t;
  }
  registerCsiHandler(t, e) {
    return this._core.registerCsiHandler(t, (i) => e(i.toArray()));
  }
  addCsiHandler(t, e) {
    return this.registerCsiHandler(t, e);
  }
  registerDcsHandler(t, e) {
    return this._core.registerDcsHandler(t, (i, r) => e(i, r.toArray()));
  }
  addDcsHandler(t, e) {
    return this.registerDcsHandler(t, e);
  }
  registerEscHandler(t, e) {
    return this._core.registerEscHandler(t, e);
  }
  addEscHandler(t, e) {
    return this.registerEscHandler(t, e);
  }
  registerOscHandler(t, e) {
    return this._core.registerOscHandler(t, e);
  }
  addOscHandler(t, e) {
    return this.registerOscHandler(t, e);
  }
};
var Ln = class {
  constructor(t) {
    this._core = t;
  }
  register(t) {
    this._core.unicodeService.register(t);
  }
  get versions() {
    return this._core.unicodeService.versions;
  }
  get activeVersion() {
    return this._core.unicodeService.activeVersion;
  }
  set activeVersion(t) {
    this._core.unicodeService.activeVersion = t;
  }
};
var Ic = ["cols", "rows"];
var Ue = 0;
var Dl = class extends D {
  constructor(t) {
    super(), this._core = this._register(new yn(t)), this._addonManager = this._register(new xn()), this._publicOptions = { ...this._core.options };
    let e = (r) => this._core.options[r], i = (r, n) => {
      this._checkReadonlyOptions(r), this._core.options[r] = n;
    };
    for (let r in this._core.options) {
      let n = { get: e.bind(this, r), set: i.bind(this, r) };
      Object.defineProperty(this._publicOptions, r, n);
    }
  }
  _checkReadonlyOptions(t) {
    if (Ic.includes(t)) throw new Error(`Option "${t}" can only be set in the constructor`);
  }
  _checkProposedApi() {
    if (!this._core.optionsService.rawOptions.allowProposedApi) throw new Error("You must set the allowProposedApi option to true to use proposed API");
  }
  get onBell() {
    return this._core.onBell;
  }
  get onBinary() {
    return this._core.onBinary;
  }
  get onCursorMove() {
    return this._core.onCursorMove;
  }
  get onData() {
    return this._core.onData;
  }
  get onKey() {
    return this._core.onKey;
  }
  get onLineFeed() {
    return this._core.onLineFeed;
  }
  get onRender() {
    return this._core.onRender;
  }
  get onResize() {
    return this._core.onResize;
  }
  get onScroll() {
    return this._core.onScroll;
  }
  get onSelectionChange() {
    return this._core.onSelectionChange;
  }
  get onTitleChange() {
    return this._core.onTitleChange;
  }
  get onWriteParsed() {
    return this._core.onWriteParsed;
  }
  get element() {
    return this._core.element;
  }
  get parser() {
    return this._parser || (this._parser = new Rn(this._core)), this._parser;
  }
  get unicode() {
    return this._checkProposedApi(), new Ln(this._core);
  }
  get textarea() {
    return this._core.textarea;
  }
  get rows() {
    return this._core.rows;
  }
  get cols() {
    return this._core.cols;
  }
  get buffer() {
    return this._buffer || (this._buffer = this._register(new Dn(this._core))), this._buffer;
  }
  get markers() {
    return this._checkProposedApi(), this._core.markers;
  }
  get modes() {
    let t = this._core.coreService.decPrivateModes, e = "none";
    switch (this._core.coreMouseService.activeProtocol) {
      case "X10":
        e = "x10";
        break;
      case "VT200":
        e = "vt200";
        break;
      case "DRAG":
        e = "drag";
        break;
      case "ANY":
        e = "any";
        break;
    }
    return { applicationCursorKeysMode: t.applicationCursorKeys, applicationKeypadMode: t.applicationKeypad, bracketedPasteMode: t.bracketedPasteMode, insertMode: this._core.coreService.modes.insertMode, mouseTrackingMode: e, originMode: t.origin, reverseWraparoundMode: t.reverseWraparound, sendFocusMode: t.sendFocus, synchronizedOutputMode: t.synchronizedOutput, wraparoundMode: t.wraparound };
  }
  get options() {
    return this._publicOptions;
  }
  set options(t) {
    for (let e in t) this._publicOptions[e] = t[e];
  }
  blur() {
    this._core.blur();
  }
  focus() {
    this._core.focus();
  }
  input(t, e = true) {
    this._core.input(t, e);
  }
  resize(t, e) {
    this._verifyIntegers(t, e), this._core.resize(t, e);
  }
  open(t) {
    this._core.open(t);
  }
  attachCustomKeyEventHandler(t) {
    this._core.attachCustomKeyEventHandler(t);
  }
  attachCustomWheelEventHandler(t) {
    this._core.attachCustomWheelEventHandler(t);
  }
  registerLinkProvider(t) {
    return this._core.registerLinkProvider(t);
  }
  registerCharacterJoiner(t) {
    return this._checkProposedApi(), this._core.registerCharacterJoiner(t);
  }
  deregisterCharacterJoiner(t) {
    this._checkProposedApi(), this._core.deregisterCharacterJoiner(t);
  }
  registerMarker(t = 0) {
    return this._verifyIntegers(t), this._core.registerMarker(t);
  }
  registerDecoration(t) {
    return this._checkProposedApi(), this._verifyPositiveIntegers(t.x ?? 0, t.width ?? 0, t.height ?? 0), this._core.registerDecoration(t);
  }
  hasSelection() {
    return this._core.hasSelection();
  }
  select(t, e, i) {
    this._verifyIntegers(t, e, i), this._core.select(t, e, i);
  }
  getSelection() {
    return this._core.getSelection();
  }
  getSelectionPosition() {
    return this._core.getSelectionPosition();
  }
  clearSelection() {
    this._core.clearSelection();
  }
  selectAll() {
    this._core.selectAll();
  }
  selectLines(t, e) {
    this._verifyIntegers(t, e), this._core.selectLines(t, e);
  }
  dispose() {
    super.dispose();
  }
  scrollLines(t) {
    this._verifyIntegers(t), this._core.scrollLines(t);
  }
  scrollPages(t) {
    this._verifyIntegers(t), this._core.scrollPages(t);
  }
  scrollToTop() {
    this._core.scrollToTop();
  }
  scrollToBottom() {
    this._core.scrollToBottom();
  }
  scrollToLine(t) {
    this._verifyIntegers(t), this._core.scrollToLine(t);
  }
  clear() {
    this._core.clear();
  }
  write(t, e) {
    this._core.write(t, e);
  }
  writeln(t, e) {
    this._core.write(t), this._core.write(`\r
`, e);
  }
  paste(t) {
    this._core.paste(t);
  }
  refresh(t, e) {
    this._verifyIntegers(t, e), this._core.refresh(t, e);
  }
  reset() {
    this._core.reset();
  }
  clearTextureAtlas() {
    this._core.clearTextureAtlas();
  }
  loadAddon(t) {
    this._addonManager.loadAddon(this, t);
  }
  static get strings() {
    return { get promptLabel() {
      return mi.get();
    }, set promptLabel(t) {
      mi.set(t);
    }, get tooMuchOutput() {
      return _i.get();
    }, set tooMuchOutput(t) {
      _i.set(t);
    } };
  }
  _verifyIntegers(...t) {
    for (Ue of t) if (Ue === 1 / 0 || isNaN(Ue) || Ue % 1 !== 0) throw new Error("This API only accepts integers");
  }
  _verifyPositiveIntegers(...t) {
    for (Ue of t) if (Ue && (Ue === 1 / 0 || isNaN(Ue) || Ue % 1 !== 0 || Ue < 0)) throw new Error("This API only accepts positive integers");
  }
};

// node_modules/@xterm/xterm/css/xterm.css
var xterm_default = `/**
 * Copyright (c) 2014 The xterm.js authors. All rights reserved.
 * Copyright (c) 2012-2013, Christopher Jeffrey (MIT License)
 * https://github.com/chjj/term.js
 * @license MIT
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in
 * all copies or substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
 * THE SOFTWARE.
 *
 * Originally forked from (with the author's permission):
 *   Fabrice Bellard's javascript vt100 for jslinux:
 *   http://bellard.org/jslinux/
 *   Copyright (c) 2011 Fabrice Bellard
 *   The original design remains. The terminal itself
 *   has been extended to include xterm CSI codes, among
 *   other features.
 */

/**
 *  Default styles for xterm.js
 */

.xterm {
    cursor: text;
    position: relative;
    user-select: none;
    -ms-user-select: none;
    -webkit-user-select: none;
}

.xterm.focus,
.xterm:focus {
    outline: none;
}

.xterm .xterm-helpers {
    position: absolute;
    top: 0;
    /**
     * The z-index of the helpers must be higher than the canvases in order for
     * IMEs to appear on top.
     */
    z-index: 5;
}

.xterm .xterm-helper-textarea {
    padding: 0;
    border: 0;
    margin: 0;
    /* Move textarea out of the screen to the far left, so that the cursor is not visible */
    position: absolute;
    opacity: 0;
    left: -9999em;
    top: 0;
    width: 0;
    height: 0;
    z-index: -5;
    /** Prevent wrapping so the IME appears against the textarea at the correct position */
    white-space: nowrap;
    overflow: hidden;
    resize: none;
}

.xterm .composition-view {
    /* TODO: Composition position got messed up somewhere */
    background: #000;
    color: #FFF;
    display: none;
    position: absolute;
    white-space: nowrap;
    z-index: 1;
}

.xterm .composition-view.active {
    display: block;
}

.xterm .xterm-viewport {
    /* On OS X this is required in order for the scroll bar to appear fully opaque */
    background-color: #000;
    overflow-y: scroll;
    cursor: default;
    position: absolute;
    right: 0;
    left: 0;
    top: 0;
    bottom: 0;
}

.xterm .xterm-screen {
    position: relative;
}

.xterm .xterm-screen canvas {
    position: absolute;
    left: 0;
    top: 0;
}

.xterm-char-measure-element {
    display: inline-block;
    visibility: hidden;
    position: absolute;
    top: 0;
    left: -9999em;
    line-height: normal;
}

.xterm.enable-mouse-events {
    /* When mouse events are enabled (eg. tmux), revert to the standard pointer cursor */
    cursor: default;
}

.xterm.xterm-cursor-pointer,
.xterm .xterm-cursor-pointer {
    cursor: pointer;
}

.xterm.column-select.focus {
    /* Column selection mode */
    cursor: crosshair;
}

.xterm .xterm-accessibility:not(.debug),
.xterm .xterm-message {
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    right: 0;
    z-index: 10;
    color: transparent;
    pointer-events: none;
}

.xterm .xterm-accessibility-tree:not(.debug) *::selection {
  color: transparent;
}

.xterm .xterm-accessibility-tree {
  font-family: monospace;
  user-select: text;
  white-space: pre;
}

.xterm .xterm-accessibility-tree > div {
  transform-origin: left;
  width: fit-content;
}

.xterm .live-region {
    position: absolute;
    left: -9999px;
    width: 1px;
    height: 1px;
    overflow: hidden;
}

.xterm-dim {
    /* Dim should not apply to background, so the opacity of the foreground color is applied
     * explicitly in the generated class and reset to 1 here */
    opacity: 1 !important;
}

.xterm-underline-1 { text-decoration: underline; }
.xterm-underline-2 { text-decoration: double underline; }
.xterm-underline-3 { text-decoration: wavy underline; }
.xterm-underline-4 { text-decoration: dotted underline; }
.xterm-underline-5 { text-decoration: dashed underline; }

.xterm-overline {
    text-decoration: overline;
}

.xterm-overline.xterm-underline-1 { text-decoration: overline underline; }
.xterm-overline.xterm-underline-2 { text-decoration: overline double underline; }
.xterm-overline.xterm-underline-3 { text-decoration: overline wavy underline; }
.xterm-overline.xterm-underline-4 { text-decoration: overline dotted underline; }
.xterm-overline.xterm-underline-5 { text-decoration: overline dashed underline; }

.xterm-strikethrough {
    text-decoration: line-through;
}

.xterm-screen .xterm-decoration-container .xterm-decoration {
	z-index: 6;
	position: absolute;
}

.xterm-screen .xterm-decoration-container .xterm-decoration.xterm-decoration-top-layer {
	z-index: 7;
}

.xterm-decoration-overview-ruler {
    z-index: 8;
    position: absolute;
    top: 0;
    right: 0;
    pointer-events: none;
}

.xterm-decoration-top {
    z-index: 2;
    position: relative;
}



/* Derived from vs/base/browser/ui/scrollbar/media/scrollbar.css */

/* xterm.js customization: Override xterm's cursor style */
.xterm .xterm-scrollable-element > .scrollbar {
    cursor: default;
}

/* Arrows */
.xterm .xterm-scrollable-element > .scrollbar > .scra {
	cursor: pointer;
	font-size: 11px !important;
}

.xterm .xterm-scrollable-element > .visible {
	opacity: 1;

	/* Background rule added for IE9 - to allow clicks on dom node */
	background:rgba(0,0,0,0);

	transition: opacity 100ms linear;
	/* In front of peek view */
	z-index: 11;
}
.xterm .xterm-scrollable-element > .invisible {
	opacity: 0;
	pointer-events: none;
}
.xterm .xterm-scrollable-element > .invisible.fade {
	transition: opacity 800ms linear;
}

/* Scrollable Content Inset Shadow */
.xterm .xterm-scrollable-element > .shadow {
	position: absolute;
	display: none;
}
.xterm .xterm-scrollable-element > .shadow.top {
	display: block;
	top: 0;
	left: 3px;
	height: 3px;
	width: 100%;
	box-shadow: var(--vscode-scrollbar-shadow, #000) 0 6px 6px -6px inset;
}
.xterm .xterm-scrollable-element > .shadow.left {
	display: block;
	top: 3px;
	left: 0;
	height: 100%;
	width: 3px;
	box-shadow: var(--vscode-scrollbar-shadow, #000) 6px 0 6px -6px inset;
}
.xterm .xterm-scrollable-element > .shadow.top-left-corner {
	display: block;
	top: 0;
	left: 0;
	height: 3px;
	width: 3px;
}
.xterm .xterm-scrollable-element > .shadow.top.left {
	box-shadow: var(--vscode-scrollbar-shadow, #000) 6px 0 6px -6px inset;
}
`;

// src/components/HarknessTerminal.tsx
import { useEffect as useEffect2, useRef as useRef2, useState as useState3 } from "react";
import { Fragment as Fragment2, jsx as jsx3, jsxs as jsxs3 } from "react/jsx-runtime";
var terminalRoute = `${API}/fusion/harkness/terminal`;
var encoder = new TextEncoder();
var termThemes = {
  nocturne: { background: "#20251f", foreground: "#f4f4e9", cursor: "#a1b68f", selectionBackground: "#455446" },
  grimoire: { background: "#f7f6f2", foreground: "#242824", cursor: "#506344", selectionBackground: "#dce3d4" }
};
function HarknessTerminal({ theme, available }) {
  const api = useAppApi2();
  const apiRef = useRef2(api);
  apiRef.current = api;
  const container = useRef2(null);
  const controls = useRef2(null);
  const terminal = useRef2(null);
  const session = useRef2("");
  const cursor = useRef2(0);
  const input = useRef2([]);
  const active = useRef2(false);
  const timeout = useRef2(void 0);
  const [status, setStatus] = useState3("");
  const [state, setState] = useState3("closed");
  function onData(text) {
    if (!session.current || input.current.length >= 48) return;
    let chunk = "";
    let size = 0;
    for (const char of text) {
      const bytes = encoder.encode(char).length;
      if (size + bytes > 4e3) {
        input.current.push(chunk);
        chunk = "";
        size = 0;
        if (input.current.length >= 48) break;
      }
      chunk += char;
      size += bytes;
    }
    if (chunk) input.current.push(chunk);
  }
  useEffect2(() => {
    if (!container.current) return;
    active.current = true;
    const term = new Dl({
      allowProposedApi: false,
      cursorBlink: false,
      convertEol: false,
      disableStdin: true,
      fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
      fontSize: 12,
      scrollback: 1700,
      screenReaderMode: true,
      theme: termThemes[theme]
    });
    terminal.current = term;
    const fit = new o();
    term.loadAddon(fit);
    term.open(container.current);
    const resize = new ResizeObserver(() => {
      if (!container.current?.clientWidth || !container.current.clientHeight) return;
      const dims = fit.proposeDimensions();
      if (dims) term.resize(Math.max(24, Math.min(240, dims.cols)), Math.max(8, Math.min(100, dims.rows)));
    });
    resize.observe(container.current);
    term.attachCustomKeyEventHandler((event) => {
      if (event.key !== "Escape" || !event.shiftKey) return true;
      event.preventDefault();
      if (event.type === "keydown") controls.current?.querySelector("button")?.focus();
      return false;
    });
    const data = term.onData(onData);
    const noClipboard = term.parser.registerOscHandler(52, () => true);
    return () => {
      active.current = false;
      resize.disconnect();
      data.dispose();
      noClipboard.dispose();
      term.dispose();
      terminal.current = null;
      const id = session.current;
      session.current = "";
      input.current = [];
      if (timeout.current !== void 0) window.clearTimeout(timeout.current);
      if (id) void apiRef.current.post(terminalRoute, { action: "close", terminal_id: id }).catch(() => void 0);
    };
  }, []);
  useEffect2(() => {
    if (terminal.current) terminal.current.options.theme = termThemes[theme];
  }, [theme]);
  async function exchange(id) {
    if (!active.current || session.current !== id || !terminal.current) return;
    const term = terminal.current;
    const chunk = input.current.shift() || "";
    let delay = 230;
    try {
      const next = await apiRef.current.post(terminalRoute, {
        action: "exchange",
        terminal_id: id,
        cursor: cursor.current,
        input: chunk,
        cols: term.cols,
        rows: term.rows
      });
      if (!active.current || session.current !== id) return;
      if (next.history_trimmed) term.clear();
      if (next.output) term.write(Uint8Array.from(window.atob(next.output), (character) => character.charCodeAt(0)));
      cursor.current = next.cursor;
      if (!next.open) {
        setStatus(next.exit_code === null ? "Textual terminal closed." : `Textual terminal exited with code ${next.exit_code}.`);
        term.options.disableStdin = true;
        session.current = "";
        setState("closed");
        return;
      }
      setStatus(chunk && next.input_bytes_accepted !== encoder.encode(chunk).length ? "Part of the terminal input was not accepted. Check the screen before retrying." : "");
    } catch (error) {
      if (!active.current || session.current !== id) return;
      delay = 1400;
      const message = error instanceof Error ? error.message : String(error);
      if (message.includes("closed")) {
        setStatus(message);
        term.options.disableStdin = true;
        session.current = "";
        setState("closed");
        return;
      }
      setStatus(chunk ? "Connection lost while sending keyboard input. Check the terminal before retrying." : "Reconnecting to the terminal\u2026");
    }
    timeout.current = window.setTimeout(() => void exchange(id), input.current.length ? 10 : delay);
  }
  async function start() {
    if (!terminal.current || state !== "closed") return;
    const term = terminal.current;
    setState("opening");
    setStatus("Starting the Textual app\u2026");
    try {
      const next = await apiRef.current.post(terminalRoute, {
        action: "open",
        theme,
        cols: Math.max(24, term.cols),
        rows: Math.max(8, term.rows)
      });
      if (!active.current) {
        void apiRef.current.post(terminalRoute, { action: "close", terminal_id: next.terminal_id }).catch(() => void 0);
        return;
      }
      session.current = next.terminal_id;
      cursor.current = 0;
      input.current = [];
      term.reset();
      term.options.disableStdin = false;
      term.focus();
      setState("open");
      setStatus("");
      void exchange(next.terminal_id);
    } catch (error) {
      if (!active.current) return;
      setState("closed");
      setStatus(error instanceof Error ? error.message : String(error));
    }
  }
  async function close() {
    const id = session.current;
    session.current = "";
    input.current = [];
    if (timeout.current !== void 0) window.clearTimeout(timeout.current);
    if (terminal.current) terminal.current.options.disableStdin = true;
    if (!id) return;
    setState("closing");
    try {
      await apiRef.current.post(terminalRoute, { action: "close", terminal_id: id });
      if (active.current) setStatus("Textual terminal closed.");
    } catch (error) {
      if (active.current) setStatus(error instanceof Error ? error.message : "The host could not confirm the terminal closed.");
    } finally {
      if (active.current) setState("closed");
    }
  }
  return /* @__PURE__ */ jsxs3("section", { className: "bb-hw-terminal", "aria-label": "Harkness Textual TUI", children: [
    /* @__PURE__ */ jsx3("style", { children: xterm_default }),
    /* @__PURE__ */ jsxs3("div", { className: "bb-hw-toolbar bb-hw-terminal-bar", ref: controls, children: [
      /* @__PURE__ */ jsxs3("strong", { children: [
        /* @__PURE__ */ jsx3(Terminal, { size: 16, "aria-hidden": "true" }),
        "Textual terminal"
      ] }),
      state === "open" ? /* @__PURE__ */ jsxs3(Fragment2, { children: [
        /* @__PURE__ */ jsxs3("button", { type: "button", className: "bb-hw-text-button", onClick: () => onData(""), children: [
          /* @__PURE__ */ jsx3(Keyboard, { size: 15 }),
          "Send Ctrl+C"
        ] }),
        /* @__PURE__ */ jsxs3("button", { type: "button", className: "bb-drawer-close", onClick: () => void close(), children: [
          /* @__PURE__ */ jsx3(Square, { size: 13 }),
          "Stop terminal"
        ] })
      ] }) : /* @__PURE__ */ jsxs3("button", { type: "button", className: "bb-send-btn primary", disabled: !available || state !== "closed", onClick: () => void start(), children: [
        /* @__PURE__ */ jsx3(Play, { size: 14 }),
        state === "opening" ? "Starting\u2026" : state === "closing" ? "Stopping\u2026" : "Start terminal"
      ] })
    ] }),
    /* @__PURE__ */ jsxs3("div", { className: "bb-hw-terminal-screen", children: [
      /* @__PURE__ */ jsx3("div", { className: "bb-hw-terminal-viewport", ref: container, onKeyDown: (event) => event.stopPropagation() }),
      state === "closed" && !status && /* @__PURE__ */ jsxs3("div", { className: "bb-hw-terminal-empty", children: [
        /* @__PURE__ */ jsx3(Terminal, { size: 26, strokeWidth: 1.5, "aria-hidden": "true" }),
        /* @__PURE__ */ jsx3("span", { children: "Terminal idle" })
      ] })
    ] }),
    /* @__PURE__ */ jsx3("p", { className: "bb-hw-note", role: "status", children: status || (state === "open" ? "Shift+Esc returns to terminal controls." : available ? "Starts in Ask mode. Workspace actions require approval." : "Harkness is unavailable on the host.") })
  ] });
}

// src/components/HarknessDrawer.tsx
import { Fragment as Fragment3, jsx as jsx4, jsxs as jsxs4 } from "react/jsx-runtime";
function localModelGroups(groups, models) {
  const remaining = new Set(models);
  const result = [];
  if (Array.isArray(groups)) {
    for (const group of groups) {
      if (typeof group?.label !== "string" || !Array.isArray(group.models)) continue;
      const ids = group.models.filter((id) => typeof id === "string" && remaining.delete(id));
      if (ids.length) result.push({ label: group.label, models: ids });
    }
  }
  if (remaining.size) result.push({ label: "Local models", models: [...remaining] });
  return result;
}
var HARKNESS_ROUTE = `${API}/fusion/harkness`;
function modelName(id) {
  return id.replace(/^local:[0-9]+:|^antigravity:/, "");
}
var AGY_EFFORTS = ["low", "medium", "high", "xhigh"];
var EFFORT_NAMES = { off: "Off", low: "Low", medium: "Medium", high: "High", max: "Max", xhigh: "Extra high" };
function agyFamily(id) {
  return modelName(id).replace(/-(low|medium|high|xhigh)$/, "");
}
function agyEffort(id) {
  return modelName(id).match(/-(low|medium|high|xhigh)$/)?.[1];
}
function familyLabel(id) {
  return id.replace(/(claude-(?:opus|sonnet|haiku))-(\d+)-(\d+)/, "$1-$2.$3").split("-").map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(" ");
}
function sessionRoute(sessionId, suffix = "") {
  return `${HARKNESS_ROUTE}/sessions/${encodeURIComponent(sessionId)}${suffix}`;
}
function sessionMessages(turns, assistant) {
  return turns.map((turn) => ({
    role: turn.role === "user" ? "user" : "assistant",
    meta: turn.role === "user" ? "You" : turn.role === "tool" ? "Studio tool" : assistant,
    text: turn.text
  }));
}
var SLASH_COMMANDS = [
  { cmd: "/help", desc: "Show all Harkness slash commands", autoRun: true },
  { cmd: "/doctor", desc: "Host RAM, SSD, model & endpoint diagnostics", autoRun: true },
  { cmd: "/mlx list", desc: "List local MLX models", autoRun: true },
  { cmd: "/mlx memory", desc: "Show the host\u2019s unified memory breakdown", autoRun: true },
  { cmd: "/mlx slots", desc: "Inspect active MLX KV cache slots", autoRun: true },
  { cmd: "/briefs", desc: "Regenerate research briefs from receipts", autoRun: true },
  { cmd: "/sync-check", desc: "Dry-run Google Drive & NotebookLM sync", autoRun: true },
  { cmd: "/plan ", desc: "Read-only architectural plan prompt", autoRun: false },
  { cmd: "/act ", desc: "Run workspace tools with approval", autoRun: false },
  { cmd: "/auto ", desc: "Run the autonomous agent with approvals", autoRun: false },
  { cmd: "/learn ", desc: "Run with Harkness learning and approvals", autoRun: false },
  { cmd: "/ask ", desc: "Direct natural-language query", autoRun: false }
];
var CLI_PRESETS = [
  { label: "/doctor", cmd: "/doctor" },
  { label: "/mlx memory", cmd: "/mlx memory" },
  { label: "/mlx list", cmd: "/mlx list" },
  { label: "/briefs", cmd: "/briefs" },
  { label: "/sync-check", cmd: "/sync-check" }
];
var MODE_LABELS = { chat: "Workbench", terminal: "Terminal", cli: "Commands" };
var VIEW_ICONS = { chat: MessageSquare, terminal: Terminal, cli: Slash };
var CHAT_MODES = { ask: "Ask", plan: "Plan", act: "Act", auto: "Auto", learn: "Learn" };
var WORKSPACE_ACTIONS = [
  { label: "Run tests", icon: ListChecks, mode: "act", text: "Find the test command most relevant to this campaign or task. Propose and execute the focused tests with my approval. Report the actual command, exit status, and any failures." },
  { label: "Update documentation", icon: FileText, mode: "act", text: "Inspect the current docs and repository evidence for this campaign. Propose and make focused updates to the appropriate local documentation with my approval. Verify source references." },
  { label: "Review research evidence", icon: FlaskConical, mode: "plan", text: "Inspect the campaign evidence folder and local benchmark reports. Summarize verified findings, unresolved blockers, and the next experiment. Give the exact evidence paths and commands." }
];
function HarknessDrawer({ open, obscured = false, activeProject, theme, provider, draftRequest }) {
  const visible = open && !obscured;
  const isAgy = provider === "antigravity";
  const cloudWorkspace = provider === "harkness-antigravity";
  const cloudModel = isAgy || cloudWorkspace;
  const assistant = isAgy ? "Antigravity CLI" : cloudWorkspace ? "Harkness with Antigravity" : "Harkness";
  const selectedSessionKey = "research-bench." + provider + ".last-session";
  const api = useAppApi3();
  const apiRef = useRef3(api);
  apiRef.current = api;
  const [mode, setMode] = useState4("chat");
  const hdTheme = theme === "pearl" ? "grimoire" : "nocturne";
  const [studioOnline, setStudioOnline] = useState4(null);
  const [omlxOnline, setOmlxOnline] = useState4(null);
  const [modelGroups, setModelGroups] = useState4([]);
  const [loadingServices, setLoadingServices] = useState4(true);
  const [serviceRevision, setServiceRevision] = useState4(0);
  const [terminalAvailable, setTerminalAvailable] = useState4(false);
  const modelKey = "research-bench." + provider + ".model";
  const [model, setModel] = useState4(() => {
    try {
      return window.localStorage.getItem(modelKey) || "";
    } catch {
      return "";
    }
  });
  function chooseModel(id) {
    setModel(id);
    try {
      window.localStorage.setItem(modelKey, id);
    } catch {
    }
  }
  const [modelEfforts, setModelEfforts] = useState4({});
  const [effortChoices, setEffortChoices] = useState4(() => {
    try {
      const parsed = JSON.parse(window.localStorage.getItem("research-bench.harkness.model-efforts") || "{}");
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
    } catch {
      return {};
    }
  });
  const localEffort = modelEfforts[model];
  const effort = localEffort?.levels.includes(effortChoices[model]) ? effortChoices[model] : localEffort?.default;
  const [agentMode, setAgentMode] = useState4("ask");
  const [sessions, setSessions] = useState4([]);
  const [activeSessionId, setActiveSessionId] = useState4("");
  const [workspace, setWorkspace] = useState4("");
  const [studioUrl, setStudioUrl] = useState4("");
  const [studioError, setStudioError] = useState4("");
  const [workbenchReady, setWorkbenchReady] = useState4(false);
  const [researchWorkspace, setResearchWorkspace] = useState4(false);
  const [nativeTuiAvailable, setNativeTuiAvailable] = useState4(false);
  const [terminalNotice, setTerminalNotice] = useState4("");
  const [terminalBusy, setTerminalBusy] = useState4(false);
  const [activeRun, setActiveRun] = useState4(null);
  const [pendingApprovals, setPendingApprovals] = useState4([]);
  const [liveReply, setLiveReply] = useState4("");
  const [activity, setActivity] = useState4([]);
  const [syncRevision, setSyncRevision] = useState4(0);
  const [telemetry, setTelemetry] = useState4({});
  const [drafts, setDrafts] = useState4({});
  const feedKey = mode;
  const draftKey = mode === "chat" ? agentMode : mode;
  const input = drafts[draftKey] ?? "";
  const [slashDismissed, setSlashDismissed] = useState4(false);
  const [selectedSlash, setSelectedSlash] = useState4(-1);
  const [busyMode, setBusyMode] = useState4(null);
  const busy = busyMode !== null || mode === "chat" && (loadingServices || studioOnline === true && activeRun !== null);
  const composerDisabled = busy || mode === "chat" && (studioOnline !== true || !model || pendingApprovals.length > 0);
  const promptHistory = useRef3({});
  const historyPosition = useRef3(null);
  const promptDraft = useRef3("");
  const inFlightRef = useRef3(false);
  const inputRef = useRef3(null);
  const selectedSessionRef = useRef3("");
  const seenDraftRef = useRef3(null);
  const sequenceRef = useRef3(0);
  const syncRevisionRef = useRef3(0);
  const slashId = useId();
  const feedRef = useRef3(null);
  const followFeed = useRef3(true);
  const [feeds, setFeeds] = useState4({});
  const messages = feeds[feedKey] ?? [];
  const canOpenStudio = typeof window !== "undefined" && ["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname);
  useEffect3(() => {
    if (!visible) return;
    let cancelled = false;
    setLoadingServices(true);
    void apiRef.current.get(`${API}/fusion/harkness/sessions`).then(async (res) => {
      if (cancelled) return;
      const source = isAgy ? res.antigravity : cloudWorkspace ? res.cloud_workbench : res;
      const online = cloudModel ? source?.available === true : res.studio_online === true;
      setStudioOnline(online);
      setOmlxOnline(isAgy ? null : res.omlx_online === true);
      const catalog = cloudModel ? source?.models : res.studio_models;
      const available = Array.isArray(catalog) ? catalog.filter((id) => typeof id === "string") : [];
      const preferred = cloudModel ? source?.default_model : res.studio_default_model;
      setModelEfforts(res.model_efforts ?? {});
      setModelGroups(localModelGroups(cloudModel ? [] : res.studio_model_groups, available));
      setModel((current) => available.includes(current) ? current : available.includes(preferred) ? preferred : available[0] ?? "");
      setWorkspace([res.workspace_name, res.git_branch].filter(Boolean).join(" \xB7 "));
      setStudioUrl(typeof res.studio_url === "string" ? res.studio_url : "");
      setStudioError(online ? available.length ? "" : "No registered models are available." : String(source?.error || assistant + " is unavailable."));
      setWorkbenchReady(!isAgy && res.workbench_ready === true);
      if (isAgy || res.workbench_ready !== true) setAgentMode((current) => current === "plan" ? "plan" : "ask");
      setResearchWorkspace(!isAgy && res.research_workspace === true);
      setNativeTuiAvailable(!cloudModel && res.native_tui_available === true);
      setTerminalAvailable(!cloudModel && (res.terminal_available ?? res.native_tui_available) === true);
      const entries = Array.isArray(source?.sessions) ? source.sessions : [];
      setSessions(entries);
      let previous = selectedSessionRef.current;
      try {
        previous || (previous = window.localStorage.getItem(selectedSessionKey) || "");
      } catch {
      }
      const restoreId = entries.some((session) => session.session_id === previous) ? previous : source?.active_session_id;
      if (entries.some((session) => session.session_id === restoreId) && typeof restoreId === "string" && restoreId) {
        try {
          const session = await readSession(restoreId);
          if (!cancelled && !inFlightRef.current) showSession(session, true);
        } catch {
          if (!cancelled) setStudioError("Could not reopen the saved conversation. Select it again to retry.");
        }
      } else if (online) {
        selectSession("");
        setActiveRun(null);
        setPendingApprovals([]);
        setLiveReply("");
        setActivity([]);
        setFeeds((previous2) => ({ ...previous2, chat: [] }));
        setModeTelemetry("chat", "");
      }
    }).catch(() => {
      if (cancelled) return;
      setStudioOnline(false);
      setOmlxOnline(null);
      setWorkbenchReady(false);
      setResearchWorkspace(false);
      setNativeTuiAvailable(false);
      setTerminalAvailable(false);
      setWorkspace("");
      setModelGroups([]);
      setModel("");
      setAgentMode((current) => current === "plan" ? "plan" : "ask");
      setStudioError("Could not reach " + assistant + ".");
    }).finally(() => {
      if (!cancelled) setLoadingServices(false);
    });
    return () => {
      cancelled = true;
    };
  }, [visible, serviceRevision, provider]);
  useEffect3(() => {
    historyPosition.current = null;
  }, [feedKey]);
  useEffect3(() => {
    if (!visible || !draftRequest || draftRequest.id === seenDraftRef.current) return;
    seenDraftRef.current = draftRequest.id;
    setMode("chat");
    setAgentMode("plan");
    updateInput(draftRequest.text.slice(0, 4e3), "plan");
    inputRef.current?.focus();
  }, [visible, draftRequest]);
  useEffect3(() => {
    if (visible && followFeed.current && feedRef.current) feedRef.current.scrollTop = feedRef.current.scrollHeight;
  }, [messages, visible, activeRun, liveReply]);
  const slashMatches = useMemo(() => {
    const trimmed = input.trimStart();
    if (isAgy || mode === "terminal" || slashDismissed || !trimmed.startsWith("/")) return [];
    const q2 = trimmed.toLowerCase();
    return SLASH_COMMANDS.filter((c) => (!cloudWorkspace || Object.keys(CHAT_MODES).some((id) => c.cmd === "/" + id)) && (mode !== "cli" || c.autoRun) && c.cmd.toLowerCase().startsWith(q2));
  }, [input, mode, slashDismissed]);
  useEffect3(() => {
    if (selectedSlash >= 0) document.getElementById(`${slashId}-${selectedSlash}`)?.scrollIntoView({ block: "nearest" });
  }, [selectedSlash, slashId]);
  useEffect3(() => {
    if (!visible || !studioOnline || !activeSessionId || !activeRun) return;
    const sessionId = activeSessionId;
    const runId = activeRun.run_id;
    let cancelled = false;
    let timer;
    const poll = async () => {
      try {
        if (isAgy || workbenchReady) {
          const response = await apiRef.current.get(sessionRoute(sessionId, `/events?after_seq=${sequenceRef.current}`));
          if (cancelled || selectedSessionRef.current !== sessionId || syncRevisionRef.current !== syncRevision) return;
          sequenceRef.current = response.cursor;
          const runEvents = response.events.filter((event) => event.run_id === runId);
          const delta = runEvents.filter((event) => event.type === "text.delta").map((event) => event.delta ?? "").join("");
          if (delta) setLiveReply((previous) => (previous + delta).slice(-16e3));
          const actions = runEvents.filter((event) => event.type.startsWith("tool.") || event.type.startsWith("approval."));
          if (actions.length) setActivity((previous) => [...previous, ...actions].slice(-60));
          const failed = runEvents.find((event) => event.type === "run.error");
          if (failed) setStudioError(failed.error || "Harkness reported a run failure.");
          if (response.active_run?.run_id === runId || response.has_more) {
            timer = window.setTimeout(poll, response.has_more ? 20 : 950);
            return;
          }
        }
        const session = await readSession(sessionId);
        if (cancelled || selectedSessionRef.current !== sessionId || syncRevisionRef.current !== syncRevision) return;
        if (session.active_run) {
          if (session.active_run.run_id !== runId) showSession(session, true);
          else timer = window.setTimeout(poll, 950);
          return;
        }
        showSession(session);
      } catch {
        if (cancelled) return;
        setModeTelemetry("chat", "Reconnecting to the saved run\u2026");
        timer = window.setTimeout(poll, 2200);
      }
    };
    void poll();
    return () => {
      cancelled = true;
      if (timer !== void 0) window.clearTimeout(timer);
    };
  }, [visible, studioOnline, activeSessionId, activeRun?.run_id, workbenchReady, syncRevision]);
  if (!open) return null;
  function appendMessage(target, message) {
    setFeeds((previous) => ({ ...previous, [target]: [...previous[target] ?? [], message] }));
  }
  function setModeTelemetry(target, value) {
    setTelemetry((previous) => ({ ...previous, [target]: value }));
  }
  function selectSession(sessionId) {
    selectedSessionRef.current = sessionId;
    setActiveSessionId(sessionId);
    try {
      window.localStorage.setItem(selectedSessionKey, sessionId);
    } catch {
    }
  }
  function showSession(res, resetActivity = false) {
    syncRevisionRef.current += 1;
    setSyncRevision(syncRevisionRef.current);
    selectSession(res.session.session_id);
    sequenceRef.current = res.after_seq;
    setActiveRun(res.active_run);
    setPendingApprovals(res.pending_approvals ?? []);
    setLiveReply("");
    if (resetActivity || res.active_run) setActivity([]);
    if (resetActivity) followFeed.current = true;
    setFeeds((previous) => ({ ...previous, chat: sessionMessages(res.turns, assistant) }));
    setSessions((previous) => [res.session, ...previous.filter((session) => session.session_id !== res.session.session_id)]);
    promptHistory.current.chat = res.turns.filter((turn) => turn.role === "user").slice(-50).map((turn) => turn.text);
    setModeTelemetry("chat", res.active_run ? "" : "Saved in Studio");
  }
  async function createSession() {
    const res = await api.post(`${HARKNESS_ROUTE}/sessions`, { provider });
    const entry = res.session;
    if (!entry?.session_id) throw new Error("Studio did not return a conversation.");
    showSession({ session: entry, turns: [], active_run: null, after_seq: 0 }, true);
    return entry.session_id;
  }
  async function changeSession(sessionId) {
    if (inFlightRef.current) return;
    inFlightRef.current = true;
    setBusyMode("chat");
    setStudioError("");
    inputRef.current?.focus();
    try {
      if (sessionId) {
        const res = await readSession(sessionId);
        showSession(res, true);
      } else {
        await createSession();
      }
      setModeTelemetry("chat", "");
      inputRef.current?.focus();
    } catch (error) {
      setStudioError(error instanceof Error ? error.message : String(error));
    } finally {
      inFlightRef.current = false;
      setBusyMode(null);
    }
  }
  function readSession(sessionId) {
    return apiRef.current.get(sessionRoute(sessionId));
  }
  function resetComposerNavigation() {
    setSlashDismissed(false);
    setSelectedSlash(-1);
    historyPosition.current = null;
  }
  function updateInput(value, target = draftKey) {
    setDrafts((previous) => ({ ...previous, [target]: value }));
    resetComposerNavigation();
  }
  async function chatInStudio(prompt, selectedMode) {
    const sessionId = activeSessionId || await createSession();
    const result = await api.post(sessionRoute(sessionId, "/messages"), {
      prompt,
      model,
      provider,
      agent_mode: selectedMode,
      ...!isAgy && { effort, experiment_id: activeProject }
    });
    if (!result.run_id) throw new Error("Studio did not confirm a run. Reload the conversation to check its status.");
    setLiveReply("");
    setActivity([]);
    setModeTelemetry("chat", "");
    setActiveRun({ run_id: result.run_id, prompt });
  }
  async function studioAction(action, approvalId) {
    if (!activeSessionId || inFlightRef.current) return;
    inFlightRef.current = true;
    setBusyMode("chat");
    setStudioError("");
    try {
      if (action === "refresh") {
        showSession(await readSession(activeSessionId));
        return;
      }
      const isDecision = action === "approve" || action === "reject";
      const suffix = isDecision ? `/approvals/${encodeURIComponent(approvalId ?? "")}` : `/${action}`;
      const payload = isDecision ? { decision: action } : action === "retry" ? { provider, model, ...!isAgy && { effort }, agent_mode: agentMode } : { provider };
      const result = await api.post(sessionRoute(activeSessionId, suffix), payload);
      if (result.run_id) {
        setActivity([]);
        setModeTelemetry("chat", "");
        setLiveReply("");
        setPendingApprovals([]);
        setActiveRun({ run_id: result.run_id, prompt: isDecision ? `Tool decision: ${action}` : "Retrying the last turn" });
      } else if (result.cancelled) {
        setModeTelemetry("chat", "Cancellation requested");
      } else {
        showSession(await readSession(activeSessionId));
      }
    } catch (error) {
      setStudioError(error instanceof Error ? error.message : String(error));
    } finally {
      inFlightRef.current = false;
      setBusyMode(null);
    }
  }
  async function openTextual() {
    setTerminalBusy(true);
    setTerminalNotice("");
    try {
      const result = await api.post(`${HARKNESS_ROUTE}/tui`, { theme: hdTheme });
      setTerminalNotice(`Terminal launch requested for ${result.workspace_name}.`);
    } catch (error) {
      setTerminalNotice(error instanceof Error ? error.message : String(error));
    } finally {
      setTerminalBusy(false);
    }
  }
  async function dispatch(textOverride, forcedMode) {
    const activeMode = forcedMode ?? mode;
    if (activeMode === "terminal") return;
    const targetFeed = activeMode;
    const activeDraft = activeMode === "chat" ? agentMode : activeMode;
    const raw = (textOverride ?? drafts[activeDraft] ?? "").trim();
    if (!raw || inFlightRef.current || activeMode === "chat" && (loadingServices || !studioOnline || !model || activeRun !== null || pendingApprovals.length > 0)) return;
    followFeed.current = true;
    inFlightRef.current = true;
    setBusyMode(activeMode);
    if (!textOverride) updateInput("", activeDraft);
    promptHistory.current[targetFeed] = [...(promptHistory.current[targetFeed] ?? []).slice(-49), raw];
    if (activeMode === "chat" && studioOnline) setStudioError("");
    const slash = !isAgy && raw.match(/^\/(ask|plan|act|auto|learn)(?:\s+|$)(.*)$/is);
    const useStudio = activeMode === "chat" && studioOnline && (cloudModel || !raw.startsWith("/") || Boolean(slash));
    if (!useStudio) appendMessage(targetFeed, { role: "user", meta: "You", text: raw });
    try {
      if (useStudio) {
        if (!model) throw new Error("No registered local Studio model is available. Refresh services to check again.");
        const text = slash ? slash[2].trim() : raw;
        if (!text) throw new Error("Enter a prompt after the slash command.");
        await chatInStudio(text, slash ? slash[1].toLowerCase() : agentMode);
      } else {
        const res = await api.post(`${API}/fusion/harkness/command`, {
          mode: activeMode,
          command: activeMode === "cli" || raw.startsWith("/") ? raw : "",
          prompt: activeMode === "chat" && !raw.startsWith("/") ? raw : "",
          experiment_id: activeProject,
          model: model || void 0,
          effort,
          agent_mode: agentMode,
          session_id: activeSessionId || void 0
        });
        const dur = res.duration_ms != null ? `${res.duration_ms}ms` : "";
        const tok = res.usage?.total_tokens ? `${res.usage.total_tokens} tok` : "";
        setModeTelemetry(targetFeed, [res.model, tok, dur].filter(Boolean).join(" \xB7 "));
        const tag = res.routed_as === "slash_help" ? "Harkness \xB7 Slash Help" : res.routed_as === "omlx_chat" ? `Harkness \xB7 ${res.model || model} (${res.effort || effort})` : `CLI \xB7 exit ${res.returncode ?? 0}${dur ? ` \xB7 ${dur}` : ""}`;
        appendMessage(targetFeed, {
          role: "assistant",
          meta: tag,
          text: res.output || res.error || "(no output)",
          reasoning: res.reasoning || null,
          tool_calls: Array.isArray(res.tool_calls) ? res.tool_calls : void 0
        });
      }
    } catch (err) {
      if (useStudio) {
        setStudioError(err instanceof Error ? err.message : String(err));
        if (!textOverride) updateInput(raw, activeDraft);
        try {
          if (selectedSessionRef.current) showSession(await readSession(selectedSessionRef.current));
        } catch {
        }
        return;
      }
      appendMessage(targetFeed, {
        role: "assistant",
        meta: "Error",
        text: err instanceof Error ? err.message : String(err)
      });
      if (!textOverride) updateInput(raw, activeDraft);
    } finally {
      inFlightRef.current = false;
      setBusyMode(null);
    }
  }
  function chooseSlash(index) {
    const item = slashMatches[index];
    if (!item) return;
    updateInput(item.autoRun ? "" : item.cmd);
    setSlashDismissed(true);
    if (item.autoRun) void dispatch(item.cmd);
    inputRef.current?.focus();
  }
  function onComposerKey(event) {
    const { key } = event;
    if (event.nativeEvent.isComposing) return;
    if (slashMatches.length) {
      if (key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        setSlashDismissed(true);
        setSelectedSlash(-1);
        return;
      } else if (key === "ArrowDown" || key === "ArrowUp") {
        event.preventDefault();
        const length2 = slashMatches.length;
        setSelectedSlash((previous) => previous < 0 ? key === "ArrowDown" ? 0 : length2 - 1 : (previous + (key === "ArrowDown" ? 1 : -1) + length2) % length2);
        return;
      } else if (key === "Enter" && !event.shiftKey && selectedSlash >= 0) {
        event.preventDefault();
        chooseSlash(selectedSlash);
        return;
      }
    }
    if (key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (!composerDisabled) void dispatch();
      return;
    }
    const history = promptHistory.current[feedKey] ?? [];
    if (key !== "ArrowUp" && key !== "ArrowDown" || !history.length) return;
    if (historyPosition.current === null && (key === "ArrowDown" || input)) return;
    event.preventDefault();
    const length = history.length;
    if (historyPosition.current === null) promptDraft.current = input;
    const next = Math.max(0, Math.min(length, (historyPosition.current ?? length) + (key === "ArrowUp" ? -1 : 1)));
    historyPosition.current = next === length ? null : next;
    setSlashDismissed(true);
    const previousPrompt = historyPosition.current === null ? promptDraft.current : history[next];
    setDrafts((previous) => ({ ...previous, [draftKey]: previousPrompt }));
  }
  const EmptyIcon = VIEW_ICONS[mode];
  const showRun = mode === "chat" && studioOnline && activeRun;
  const showActions = mode === "chat" && workbenchReady && !activeRun && !pendingApprovals.length;
  const agyModels = cloudModel ? modelGroups.flatMap((group) => group.models) : [];
  const families = [...new Set(agyModels.map(agyFamily))];
  const family = agyFamily(model);
  const variants = agyModels.filter((id) => agyFamily(id) === family);
  const efforts = AGY_EFFORTS.filter((level) => variants.some((id) => agyEffort(id) === level));
  function changeFamily(key) {
    const choices = agyModels.filter((id) => agyFamily(id) === key);
    const currentEffort = agyEffort(model);
    const preference = AGY_EFFORTS.slice(0, AGY_EFFORTS.findIndex((level) => level === currentEffort) + 1).reverse();
    const next = preference.map((level) => choices.find((id) => agyEffort(id) === level)).find(Boolean) ?? choices[0];
    if (next) chooseModel(next);
  }
  function workspaceActions() {
    return /* @__PURE__ */ jsx4("div", { className: "bb-hw-shortcuts", children: WORKSPACE_ACTIONS.map(({ label: label2, icon: Icon2, mode: target, text }) => /* @__PURE__ */ jsxs4("button", { type: "button", className: "bb-hw-shortcut", disabled: busy, onClick: () => {
      setAgentMode(target);
      updateInput(text, target);
      inputRef.current?.focus();
    }, children: [
      /* @__PURE__ */ jsx4(Icon2, { "aria-hidden": "true", size: 16 }),
      label2
    ] }, label2)) });
  }
  return /* @__PURE__ */ jsxs4("section", { className: "bb-hw-body", hidden: obscured, "data-mode": mode, "aria-label": assistant + " workbench", children: [
    cloudWorkspace && /* @__PURE__ */ jsx4("p", { className: "bb-hw-scope", children: "This cloud model receives the conversation, project context and requested tool results. Harkness handles workspace tools and approvals." }),
    /* @__PURE__ */ jsxs4("header", { className: "bb-drawer-header", children: [
      !isAgy && workspace && /* @__PURE__ */ jsxs4("div", { className: "bb-hw-workspace", title: workspace, children: [
        /* @__PURE__ */ jsx4(FolderGit2, { size: 12 }),
        workspace
      ] }),
      !cloudModel && /* @__PURE__ */ jsx4("div", { className: "bb-drawer-modes", role: "group", "aria-label": "Harkness views", children: ["chat", "terminal", "cli"].map((target) => {
        const Icon2 = VIEW_ICONS[target];
        return /* @__PURE__ */ jsxs4("button", { type: "button", className: "bb-hw-tab", "aria-pressed": mode === target, onClick: () => {
          setMode(target);
          followFeed.current = true;
          resetComposerNavigation();
        }, children: [
          /* @__PURE__ */ jsx4(Icon2, { "aria-hidden": "true", size: 16 }),
          /* @__PURE__ */ jsx4("span", { children: MODE_LABELS[target] })
        ] }, target);
      }) }),
      mode === "chat" && studioOnline && /* @__PURE__ */ jsxs4("div", { className: "bb-drawer-session", children: [
        /* @__PURE__ */ jsx4(History, { "aria-hidden": "true", size: 15 }),
        /* @__PURE__ */ jsxs4("select", { "aria-label": "Conversation", value: activeSessionId, disabled: busy, onChange: (event) => void changeSession(event.target.value), children: [
          /* @__PURE__ */ jsx4("option", { value: "", disabled: true, children: "Choose a conversation" }),
          sessions.map((session) => /* @__PURE__ */ jsxs4("option", { value: session.session_id, children: [
            session.title,
            session.running ? " \xB7 Running" : ""
          ] }, session.session_id))
        ] }),
        /* @__PURE__ */ jsx4("button", { type: "button", className: "bb-hw-icon", title: "New session", "aria-label": "New session", disabled: busy, onClick: () => void changeSession(""), children: /* @__PURE__ */ jsx4(Plus, { size: 17 }) }),
        activeSessionId && /* @__PURE__ */ jsx4(
          "button",
          {
            type: "button",
            className: "bb-hw-icon",
            title: "Refresh conversation",
            "aria-label": "Refresh conversation",
            disabled: busyMode !== null || loadingServices,
            onClick: () => void studioAction("refresh"),
            children: /* @__PURE__ */ jsx4(RefreshCw, { size: 15 })
          }
        ),
        activeSessionId && /* @__PURE__ */ jsxs4(Fragment3, { children: [
          !isAgy && /* @__PURE__ */ jsx4(
            "button",
            {
              type: "button",
              className: "bb-hw-icon",
              "aria-label": "Compact context",
              title: "Compact context",
              disabled: busy || Boolean(pendingApprovals.length),
              onClick: () => void studioAction("compact"),
              children: /* @__PURE__ */ jsx4(ClipboardList, { size: 15 })
            }
          ),
          /* @__PURE__ */ jsx4(
            "button",
            {
              type: "button",
              className: "bb-hw-icon",
              "aria-label": "Retry last turn",
              title: "Retry last turn",
              disabled: busy || !model || Boolean(pendingApprovals.length) || !messages.some((m) => m.role === "user"),
              onClick: () => void studioAction("retry"),
              children: /* @__PURE__ */ jsx4(RotateCcw, { size: 15 })
            }
          )
        ] })
      ] })
    ] }),
    mode === "terminal" ? /* @__PURE__ */ jsx4(HarknessTerminal, { theme: hdTheme, available: terminalAvailable }) : /* @__PURE__ */ jsxs4(
      "div",
      {
        className: "bb-chat-feed",
        ref: feedRef,
        onScroll: (event) => {
          const el2 = event.currentTarget;
          followFeed.current = el2.scrollHeight - el2.scrollTop - el2.clientHeight < 60;
        },
        role: "log",
        "aria-label": MODE_LABELS[mode],
        "aria-live": "polite",
        "aria-busy": busyMode === mode || Boolean(showRun),
        children: [
          messages.length === 0 && !showRun && /* @__PURE__ */ jsxs4("div", { className: "bb-drawer-empty", children: [
            /* @__PURE__ */ jsx4("span", { className: "bb-hw-view-icon", "aria-hidden": "true", children: /* @__PURE__ */ jsx4(EmptyIcon, { size: 26, strokeWidth: 1.5 }) }),
            /* @__PURE__ */ jsx4("h3", { children: mode === "chat" ? isAgy ? "Ask Antigravity" : "Start a work session" : "Run a Harkness command" }),
            /* @__PURE__ */ jsx4("p", { children: mode === "chat" ? isAgy ? "Send a question or plan to Antigravity CLI. This conversation is sent with your message." : "Ask about the workspace or continue a saved conversation." : "Choose a command or enter one below." }),
            showActions && workspaceActions(),
            mode === "chat" && !isAgy && /* @__PURE__ */ jsxs4("button", { type: "button", className: "bb-hw-text-button", onClick: () => {
              updateInput("/");
              inputRef.current?.focus();
            }, children: [
              /* @__PURE__ */ jsx4(Command, { size: 15, "aria-hidden": "true" }),
              "Browse commands"
            ] }),
            mode === "cli" && /* @__PURE__ */ jsx4("div", { className: "bb-hw-shortcuts", children: CLI_PRESETS.map((item) => /* @__PURE__ */ jsx4("button", { type: "button", className: "bb-hw-shortcut bb-mono", disabled: busy, onClick: () => void dispatch(item.cmd, "cli"), children: item.label }, item.cmd)) })
          ] }),
          messages.length > 0 && showActions && /* @__PURE__ */ jsxs4("details", { className: "bb-hw-tools", children: [
            /* @__PURE__ */ jsx4("summary", { children: "Workspace actions" }),
            workspaceActions()
          ] }),
          messages.map((m, idx) => /* @__PURE__ */ jsxs4("div", { className: `bb-msg ${m.role}`, children: [
            /* @__PURE__ */ jsx4("div", { className: "bb-msg-meta", children: m.meta }),
            m.reasoning && /* @__PURE__ */ jsxs4("details", { style: { marginBottom: 6, fontSize: 11.5, color: "var(--hd-muted)" }, children: [
              /* @__PURE__ */ jsx4("summary", { style: { cursor: "pointer" }, children: "Thinking trace" }),
              /* @__PURE__ */ jsx4("div", { style: { marginTop: 4, whiteSpace: "pre-wrap" }, children: m.reasoning })
            ] }),
            m.tool_calls && m.tool_calls.length > 0 && /* @__PURE__ */ jsx4("div", { style: { display: "grid", gap: 4, marginBottom: 6 }, children: m.tool_calls.map((tc2, ti2) => /* @__PURE__ */ jsxs4("details", { style: { border: "1px solid var(--hd-border)", borderRadius: 7, padding: "4px 8px", fontSize: 11 }, children: [
              /* @__PURE__ */ jsxs4("summary", { style: { cursor: "pointer", fontFamily: "ui-monospace, monospace" }, children: [
                tc2.status === "ok" ? "\u2713" : "\u2717",
                " ",
                tc2.name,
                " ",
                tc2.duration_ms != null ? `(${tc2.duration_ms}ms)` : ""
              ] }),
              tc2.output && /* @__PURE__ */ jsx4("pre", { style: { margin: "6px 0 0", overflowX: "auto", fontSize: 11, whiteSpace: "pre-wrap" }, children: tc2.output })
            ] }, tc2.id || ti2)) }),
            m.role === "assistant" ? /* @__PURE__ */ jsx4(MarkdownRenderer, { text: m.text }) : /* @__PURE__ */ jsx4("div", { children: m.text })
          ] }, idx)),
          mode === "chat" && studioOnline && activity.length > 0 && /* @__PURE__ */ jsxs4("details", { className: "bb-hw-tools", open: Boolean(activeRun) || void 0, children: [
            /* @__PURE__ */ jsxs4("summary", { children: [
              "Run activity ",
              /* @__PURE__ */ jsx4("span", { children: activity.length })
            ] }),
            /* @__PURE__ */ jsx4("ol", { className: "bb-hw-activity", children: activity.map((event) => /* @__PURE__ */ jsxs4("li", { children: [
              /* @__PURE__ */ jsxs4("strong", { children: [
                event.type === "tool.call" ? "Requested" : event.type === "tool.result" ? event.ok ? "Completed" : "Failed" : "Approval",
                event.tool ? ` \xB7 ${event.tool}` : ""
              ] }),
              (event.output || event.error) && /* @__PURE__ */ jsx4("pre", { children: event.error || event.output })
            ] }, event.seq)) })
          ] }),
          showRun && activeRun && /* @__PURE__ */ jsxs4("div", { className: "bb-hw-run", children: [
            /* @__PURE__ */ jsx4("div", { className: "bb-hw-toolbar", children: /* @__PURE__ */ jsxs4("strong", { className: "bb-hw-run-title", children: [
              /* @__PURE__ */ jsx4("span", { className: "bb-hw-dot" }),
              "Running in ",
              isAgy ? assistant : "Studio"
            ] }) }),
            /* @__PURE__ */ jsx4("p", { children: activeRun.prompt }),
            liveReply && /* @__PURE__ */ jsx4(MarkdownRenderer, { text: liveReply })
          ] }),
          mode === "chat" && studioOnline && pendingApprovals.map((approval) => /* @__PURE__ */ jsxs4("section", { className: "bb-hw-approval", "aria-label": "Harkness approval request", children: [
            /* @__PURE__ */ jsx4("strong", { children: "Approve workspace action" }),
            /* @__PURE__ */ jsx4("pre", { children: approval.summary || approval.tool_name }),
            approval.preview_diffs?.map((diff) => /* @__PURE__ */ jsxs4("details", { children: [
              /* @__PURE__ */ jsx4("summary", { children: diff.path }),
              /* @__PURE__ */ jsx4("pre", { children: (diff.diff_lines ?? []).join("\n") })
            ] }, diff.path)),
            /* @__PURE__ */ jsxs4("div", { className: "bb-hw-toolbar", children: [
              /* @__PURE__ */ jsxs4(
                "button",
                {
                  type: "button",
                  className: "bb-send-btn primary",
                  disabled: busyMode !== null || loadingServices || !workbenchReady || approval.resolving,
                  onClick: () => void studioAction("approve", approval.approval_id),
                  children: [
                    /* @__PURE__ */ jsx4(Check, { size: 14 }),
                    "Approve"
                  ]
                }
              ),
              /* @__PURE__ */ jsxs4(
                "button",
                {
                  type: "button",
                  className: "bb-drawer-close",
                  disabled: busyMode !== null || loadingServices || !workbenchReady || approval.resolving,
                  onClick: () => void studioAction("reject", approval.approval_id),
                  children: [
                    /* @__PURE__ */ jsx4(X, { size: 14 }),
                    "Reject"
                  ]
                }
              )
            ] })
          ] }, approval.approval_id))
        ]
      }
    ),
    mode !== "terminal" && /* @__PURE__ */ jsxs4("div", { className: "bb-drawer-composer", children: [
      mode === "chat" && studioError && /* @__PURE__ */ jsxs4("div", { className: "bb-hw-notice", role: "status", children: [
        /* @__PURE__ */ jsx4("span", { children: studioError }),
        /* @__PURE__ */ jsx4("button", { type: "button", className: "bb-hw-icon", title: "Refresh services", "aria-label": "Refresh services", disabled: busyMode !== null || loadingServices, onClick: () => setServiceRevision((r) => r + 1), children: /* @__PURE__ */ jsx4(RefreshCw, { size: 15 }) })
      ] }),
      slashMatches.length > 0 && /* @__PURE__ */ jsx4("div", { className: "bb-slash-menu", id: slashId, role: "listbox", "aria-label": "Harkness slash commands", children: slashMatches.map((item, index) => /* @__PURE__ */ jsxs4(
        "button",
        {
          id: `${slashId}-${index}`,
          type: "button",
          role: "option",
          tabIndex: -1,
          "aria-selected": index === selectedSlash,
          className: "bb-slash-item",
          onMouseDown: (event) => event.preventDefault(),
          onClick: () => chooseSlash(index),
          children: [
            /* @__PURE__ */ jsx4("strong", { style: { fontFamily: "ui-monospace, monospace" }, children: item.cmd.trim() }),
            /* @__PURE__ */ jsx4("span", { style: { color: "var(--hd-muted)" }, children: item.desc })
          ]
        },
        item.cmd
      )) }),
      mode === "chat" && studioOnline && workbenchReady && activeProject && /* @__PURE__ */ jsxs4("p", { className: "bb-hw-context", title: activeProject, children: [
        /* @__PURE__ */ jsx4(FolderGit2, { size: 12, "aria-hidden": "true" }),
        researchWorkspace ? `Campaign \xB7 ${activeProject}` : "Research files are outside this Studio workspace."
      ] }),
      /* @__PURE__ */ jsxs4(
        "form",
        {
          onSubmit: (e) => {
            e.preventDefault();
            inputRef.current?.focus();
            void dispatch();
          },
          children: [
            /* @__PURE__ */ jsx4(
              "textarea",
              {
                ref: inputRef,
                className: `bb-input ${mode === "cli" ? "bb-mono" : ""}`,
                placeholder: mode === "chat" ? isAgy ? "Ask Antigravity\u2026" : "Give Harkness a task\u2026" : "Enter a command\u2026",
                "aria-label": mode === "cli" ? "Harkness command" : assistant + " message",
                "aria-autocomplete": isAgy ? void 0 : "list",
                "aria-controls": slashMatches.length ? slashId : void 0,
                "aria-activedescendant": selectedSlash >= 0 && slashMatches.length ? `${slashId}-${selectedSlash}` : void 0,
                autoComplete: "off",
                rows: 1,
                maxLength: 4e3,
                value: input,
                onKeyDown: onComposerKey,
                onChange: (e) => updateInput(e.target.value)
              }
            ),
            /* @__PURE__ */ jsxs4("div", { className: "bb-hw-composer-bar", children: [
              mode === "chat" && /* @__PURE__ */ jsxs4("div", { className: "bb-hw-controls", children: [
                /* @__PURE__ */ jsxs4("label", { className: "bb-hw-model", children: [
                  "Model",
                  /* @__PURE__ */ jsxs4(
                    "select",
                    {
                      title: model ? modelName(model) : void 0,
                      value: cloudModel ? family : model,
                      disabled: busy || !model,
                      onChange: (event) => cloudModel ? changeFamily(event.target.value) : chooseModel(event.target.value),
                      children: [
                        !model && /* @__PURE__ */ jsx4("option", { value: "", children: loadingServices ? "Loading\u2026" : "Unavailable" }),
                        cloudModel ? families.map((id) => /* @__PURE__ */ jsx4("option", { value: id, children: familyLabel(id) }, id)) : modelGroups.map((group) => /* @__PURE__ */ jsx4("optgroup", { label: group.label, children: group.models.map((id) => /* @__PURE__ */ jsx4("option", { value: id, children: modelName(id) }, id)) }, group.label))
                      ]
                    }
                  )
                ] }),
                (cloudModel ? efforts.length > 0 : Boolean(localEffort)) && /* @__PURE__ */ jsxs4("label", { children: [
                  "Effort",
                  /* @__PURE__ */ jsx4("select", { value: cloudModel ? agyEffort(model) : effort, disabled: busy || !model, onChange: (event) => {
                    const value = event.target.value;
                    if (!cloudModel) {
                      const next = { ...effortChoices, [model]: value };
                      setEffortChoices(next);
                      try {
                        window.localStorage.setItem("research-bench.harkness.model-efforts", JSON.stringify(next));
                      } catch {
                      }
                    } else {
                      const id = variants.find((candidate) => agyEffort(candidate) === value);
                      if (id) chooseModel(id);
                    }
                  }, children: (cloudModel ? efforts : localEffort?.levels ?? []).map((id) => /* @__PURE__ */ jsx4("option", { value: id, children: EFFORT_NAMES[id] }, id)) })
                ] }),
                /* @__PURE__ */ jsxs4("label", { children: [
                  "Mode",
                  /* @__PURE__ */ jsx4("select", { value: agentMode, disabled: busy, onChange: (event) => {
                    setAgentMode(event.target.value);
                    resetComposerNavigation();
                  }, children: Object.entries(CHAT_MODES).filter(([id]) => !isAgy || id === "ask" || id === "plan").map(([id, label2]) => /* @__PURE__ */ jsx4("option", { value: id, disabled: !workbenchReady && !["ask", "plan"].includes(id), children: label2 }, id)) })
                ] })
              ] }),
              showRun ? /* @__PURE__ */ jsx4(
                "button",
                {
                  type: "button",
                  className: "bb-send-btn primary bb-hw-send",
                  "aria-label": "Stop run",
                  title: "Stop run",
                  disabled: busyMode !== null,
                  onClick: () => void studioAction("cancel"),
                  children: /* @__PURE__ */ jsx4(Square, { size: 15, fill: "currentColor" })
                }
              ) : /* @__PURE__ */ jsx4(
                "button",
                {
                  type: "submit",
                  className: "bb-send-btn primary bb-hw-send",
                  "aria-label": mode === "cli" ? "Run command" : "Send message",
                  title: mode === "cli" ? "Run command" : "Send message",
                  disabled: composerDisabled || !input.trim(),
                  children: /* @__PURE__ */ jsx4(ArrowUp, { size: 19 })
                }
              )
            ] })
          ]
        }
      )
    ] }),
    /* @__PURE__ */ jsxs4("footer", { className: "bb-drawer-footer", children: [
      /* @__PURE__ */ jsx4("span", { className: "bb-hw-receipt", "aria-live": "polite", children: busyMode ? `Working in ${MODE_LABELS[busyMode]}\u2026` : showRun ? telemetry.chat === "Cancellation requested" ? telemetry.chat : "Run in progress" : telemetry[feedKey] || "" }),
      isAgy ? /* @__PURE__ */ jsxs4("span", { className: "bb-hw-health", "data-online": studioOnline, children: [
        /* @__PURE__ */ jsx4("i", {}),
        studioOnline === null ? "Checking CLI\u2026" : studioOnline ? "Antigravity CLI available" : "Antigravity CLI unavailable"
      ] }) : /* @__PURE__ */ jsxs4("span", { className: "bb-hw-services", children: [
        /* @__PURE__ */ jsxs4("span", { className: "bb-hw-health", "data-online": studioOnline, children: [
          /* @__PURE__ */ jsx4("i", { "aria-hidden": "true" }),
          canOpenStudio && studioOnline && studioUrl ? /* @__PURE__ */ jsxs4("a", { href: studioUrl, target: "_blank", rel: "noreferrer", "aria-label": "Open Studio", title: "Open Studio", children: [
            "Studio ",
            /* @__PURE__ */ jsx4(ExternalLink, { size: 11 })
          ] }) : `Studio ${studioOnline === null ? "checking" : studioOnline ? "online" : "offline"}`
        ] }),
        /* @__PURE__ */ jsxs4("span", { className: "bb-hw-health", "data-online": omlxOnline, children: [
          /* @__PURE__ */ jsx4("i", { "aria-hidden": "true" }),
          "MLX ",
          omlxOnline === null ? "unknown" : omlxOnline ? "online" : "offline"
        ] }),
        canOpenStudio && nativeTuiAvailable && /* @__PURE__ */ jsx4(
          "button",
          {
            type: "button",
            className: "bb-hw-icon",
            title: "Open in macOS Terminal",
            "aria-label": "Open in macOS Terminal",
            disabled: terminalBusy,
            onClick: () => void openTextual(),
            children: /* @__PURE__ */ jsx4(Terminal, { size: 15 })
          }
        )
      ] }),
      terminalNotice && /* @__PURE__ */ jsx4("span", { className: "bb-hw-note", role: "status", children: terminalNotice })
    ] })
  ] });
}

// src/components/ConductorWorkbench.tsx
import * as sdk from "@kirocrew/app-sdk";
import { useEffect as useEffect4, useLayoutEffect, useRef as useRef4, useState as useState5 } from "react";
import { Fragment as Fragment4, jsx as jsx5, jsxs as jsxs5 } from "react/jsx-runtime";
var appDetail = "/apps/detail/ai-research-bench";
var route = "/api/apps/ai-research-bench/conductor";
function conductorError(reason) {
  let payload = reason;
  const sdkPermission = payload?.name === "AppApiPermissionError" || /^\[app-sdk\] App "ai-research-bench" not permitted to access \/api\/(apps\/ai-research-bench|chat\/slots)(?:\/|\. Declared:)/.test(payload?.message || "");
  if (typeof payload?.body === "string") {
    try {
      const body = JSON.parse(payload.body);
      if (body && typeof body === "object") payload = body;
    } catch {
    }
  }
  if (sdkPermission || payload?.code === "app_permissions_pending") {
    return { permission: true, message: "Review the Bench\u2019s native chat access in KiroCrew, then retry." };
  }
  return { permission: false, message: typeof payload?.error === "string" && payload.error || typeof payload?.message === "string" && payload.message || String(reason) };
}
function verified(binding) {
  return binding?.available === true && !!binding.model && !!binding.backend;
}
async function bindSession(api, project, expected) {
  const session = await api.post(route + "/session", { experiment_id: project });
  if (session?.error || session?.code) throw session;
  if (!session?.slot_key || !session.model || session.model !== expected.model || session.backend !== expected.backend) {
    throw new Error("The host could not bind the selected conductor route.");
  }
  return { ...session, available: true };
}
async function checkSlotAccess(api, binding) {
  if (verified(binding) && binding.slot_key) {
    await api.get("/api/chat/slots/" + encodeURIComponent(binding.slot_key) + "?limit=1");
  }
}
function PermissionActions({ retry, busy }) {
  const navigate = sdk.useNavigate?.();
  return /* @__PURE__ */ jsxs5("div", { className: "bb-hw-shortcuts", children: [
    /* @__PURE__ */ jsxs5("a", { className: "bb-hw-shortcut", href: appDetail, onClick: (event) => {
      if (!navigate || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      navigate(appDetail);
    }, children: [
      /* @__PURE__ */ jsx5(ShieldCheck, { size: 15, "aria-hidden": "true" }),
      "Review permissions"
    ] }),
    /* @__PURE__ */ jsxs5("button", { type: "button", className: "bb-hw-shortcut", disabled: busy, onClick: retry, children: [
      /* @__PURE__ */ jsx5(RefreshCw, { size: 14, "aria-hidden": "true" }),
      "Retry"
    ] })
  ] });
}
function ConductorWorkbench({ activeProject, obscured }) {
  return /* @__PURE__ */ jsx5(CampaignConversation, { activeProject, obscured }, activeProject);
}
function CampaignConversation({ activeProject, obscured }) {
  const api = sdk.useAppApi();
  const apiRef = useRef4(api);
  apiRef.current = api;
  const [binding, setBinding] = useState5(null);
  const [failure, setFailure] = useState5(null);
  const [loading, setLoading] = useState5(Boolean(activeProject && sdk.ChatEmbed));
  const [revision, setRevision] = useState5(0);
  const opening = useRef4(false);
  const resumeOpen = useRef4(false);
  const mounted = useRef4(false);
  useLayoutEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  useEffect4(() => {
    let current = true;
    if (!activeProject || !sdk.ChatEmbed) return;
    const project = activeProject;
    async function check() {
      setLoading(true);
      try {
        let result = await apiRef.current.get(route + "?experiment_id=" + encodeURIComponent(project));
        if (!current) return;
        if (result?.code === "app_permissions_pending") throw result;
        if (resumeOpen.current && verified(result) && !result.slot_key) {
          result = await bindSession(apiRef.current, project, result);
        }
        if (!current) return;
        await checkSlotAccess(apiRef.current, result);
        if (!current) return;
        resumeOpen.current = false;
        setBinding(result);
        setFailure(null);
      } catch (reason) {
        if (current) {
          const error = conductorError(reason);
          if (!error.permission) resumeOpen.current = false;
          setBinding((previous) => verified(previous) && previous.slot_key ? previous : null);
          setFailure(error);
        }
      } finally {
        if (current) setLoading(false);
      }
    }
    void check();
    return () => {
      current = false;
    };
  }, [activeProject, revision]);
  async function openConversation() {
    if (!mounted.current || opening.current || loading || !verified(binding) || !activeProject) return;
    opening.current = true;
    setLoading(true);
    setFailure(null);
    try {
      const session = await bindSession(api, activeProject, binding);
      if (!mounted.current) return;
      await checkSlotAccess(api, session);
      if (mounted.current) setBinding(session);
    } catch (reason) {
      if (mounted.current) {
        const error = conductorError(reason);
        resumeOpen.current = error.permission;
        setFailure(error);
      }
    } finally {
      opening.current = false;
      if (mounted.current) setLoading(false);
    }
  }
  const Embed = sdk.ChatEmbed;
  const slot = verified(binding) ? binding.slot_key : void 0;
  const checkAgain = () => setRevision((n) => n + 1);
  const recovery = failure?.permission && /* @__PURE__ */ jsx5(PermissionActions, { busy: loading, retry: checkAgain });
  return /* @__PURE__ */ jsx5("section", { className: "bb-conductor", hidden: obscured, "aria-label": "KiroCrew Conductor workbench", children: Embed && slot ? /* @__PURE__ */ jsxs5(Fragment4, { children: [
    /* @__PURE__ */ jsx5("div", { className: "bb-hw-workspace", children: binding.model }),
    /* @__PURE__ */ jsx5(
      Embed,
      {
        slotKey: slot,
        agent: "ai-research-bench-conductor",
        frameless: true,
        startAtBottom: true,
        composerMaxHeight: 120,
        hide: ["attach"],
        placeholder: "Ask the campaign conductor\u2026",
        onSend: async (message, meta) => {
          if (!mounted.current) throw new Error("The campaign conversation has closed.");
          try {
            if (meta?.files?.length) throw new Error("The campaign conductor accepts text only.");
            const result = await api.post(route + "/messages", {
              experiment_id: activeProject,
              slot_key: slot,
              message,
              meta: { sendId: meta?.sendId }
            });
            if (result?.error || result?.code) throw result;
            if (result?.ok !== true) throw new Error("The host declined this turn.");
            if (mounted.current) setFailure(null);
          } catch (reason) {
            const error = conductorError(reason);
            if (mounted.current) setFailure(error);
            throw reason instanceof Error ? reason : new Error(error.message);
          }
        }
      },
      slot
    ),
    failure && /* @__PURE__ */ jsxs5("div", { className: "bb-hw-notice bb-conductor-feedback", children: [
      /* @__PURE__ */ jsx5("span", { role: "status", children: failure.message }),
      recovery
    ] })
  ] }) : /* @__PURE__ */ jsxs5("div", { className: "bb-conductor-start bb-drawer-empty", children: [
    /* @__PURE__ */ jsx5("span", { className: "bb-hw-view-icon", children: /* @__PURE__ */ jsx5(MessageSquare, { size: 24 }) }),
    /* @__PURE__ */ jsx5("h3", { children: "Campaign conductor" }),
    /* @__PURE__ */ jsx5("p", { role: "status", children: loading ? opening.current ? "Opening the conversation\u2026" : "Checking the campaign session\u2026" : failure?.message || (!sdk.ChatEmbed ? "This version of KiroCrew does not provide embedded chat." : !activeProject ? "Select a campaign to open its conductor." : verified(binding) ? `Open the KiroCrew conversation for this campaign using ${binding.model}.` : binding?.error || "The host has no verified conductor route for this campaign.") }),
    recovery || (verified(binding) ? /* @__PURE__ */ jsxs5("button", { type: "button", className: "bb-hw-shortcut", disabled: loading, onClick: () => void openConversation(), children: [
      /* @__PURE__ */ jsx5(MessagesSquare, { size: 15, "aria-hidden": "true" }),
      "Open conversation"
    ] }) : activeProject && sdk.ChatEmbed && /* @__PURE__ */ jsxs5("button", { type: "button", className: "bb-hw-shortcut", disabled: loading, onClick: checkAgain, children: [
      /* @__PURE__ */ jsx5(RefreshCw, { size: 14, "aria-hidden": "true" }),
      "Check again"
    ] }))
  ] }) });
}

// src/components/NotebookWorkbench.tsx
import { useAppApi as useAppApi5 } from "@kirocrew/app-sdk";
import { useEffect as useEffect5, useRef as useRef5, useState as useState8 } from "react";

// src/components/JsonPreview.tsx
import { useMemo as useMemo2, useState as useState6 } from "react";
import { Fragment as Fragment5, jsx as jsx6, jsxs as jsxs6 } from "react/jsx-runtime";
var NumericLiteral = class {
  constructor(source) {
    this.source = source;
  }
};
var PAGE = 40;
var STRING_OR_NUMBER = /"(?:\\[\s\S]|[^"\\])*"(\s*:)?|-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/g;
function parseValue(content) {
  try {
    JSON.parse(content);
    const encoded = content.replace(STRING_OR_NUMBER, (token, keySuffix, offset) => {
      if (token[0] !== '"') return `"n${token}"`;
      const prefix = keySuffix ? `${offset}:` : "s";
      return `"${prefix}${token.slice(1)}`;
    });
    const value = JSON.parse(encoded, (_key, item) => {
      if (typeof item !== "string") return item;
      return item[0] === "n" ? new NumericLiteral(item.slice(1)) : item.slice(1);
    });
    return { value };
  } catch (error) {
    if (error instanceof RangeError) return { error: "This JSON is too deeply nested to expand. Showing the original source." };
    return { error: "Invalid JSON. Showing the original source." };
  }
}
function isCollection(value) {
  return value !== null && typeof value === "object" && !(value instanceof NumericLiteral);
}
function countLabel(size, noun) {
  return `${size} ${noun}${size === 1 ? "" : "s"}`;
}
function collectionSize(value) {
  return Array.isArray(value) ? countLabel(value.length, "item") : countLabel(Object.keys(value).length, "field");
}
function More({ remaining, onClick }) {
  if (remaining <= 0) return null;
  return /* @__PURE__ */ jsxs6("button", { className: "bb-chip", type: "button", onClick, children: [
    "Show ",
    Math.min(PAGE, remaining),
    " more"
  ] });
}
function fieldName(key) {
  return /^[A-Za-z_][A-Za-z0-9_]*$/.test(key) ? key : JSON.stringify(key);
}
function Entries({ value }) {
  const [limit, setLimit] = useState6(PAGE);
  const fields = useMemo2(() => Object.entries(value), [value]);
  return /* @__PURE__ */ jsxs6("div", { className: "bb-json-entries", children: [
    fields.slice(0, limit).map(([key, item]) => /* @__PURE__ */ jsx6(Field, { name: Array.isArray(value) ? `[${key}]` : fieldName(key.slice(key.indexOf(":") + 1)), value: item }, key)),
    /* @__PURE__ */ jsx6(More, { remaining: fields.length - limit, onClick: () => setLimit((count) => count + PAGE) })
  ] });
}
function Scalar({ value }) {
  return /* @__PURE__ */ jsx6("code", { children: value instanceof NumericLiteral ? value.source : JSON.stringify(value) });
}
function Field({ name, value }) {
  const [open, setOpen] = useState6(false);
  const field = /* @__PURE__ */ jsx6("span", { className: "bb-json-key", children: name });
  if (isCollection(value)) {
    return /* @__PURE__ */ jsxs6("details", { onToggle: (event) => setOpen(event.currentTarget.open), children: [
      /* @__PURE__ */ jsxs6("summary", { children: [
        field,
        /* @__PURE__ */ jsx6("span", { className: "bb-muted", children: collectionSize(value) })
      ] }),
      open && /* @__PURE__ */ jsx6(Entries, { value })
    ] });
  }
  return /* @__PURE__ */ jsxs6("div", { className: "bb-json-field", children: [
    field,
    /* @__PURE__ */ jsx6(Scalar, { value })
  ] });
}
function SourceNotice({ message, content }) {
  return /* @__PURE__ */ jsxs6(Fragment5, { children: [
    /* @__PURE__ */ jsx6("p", { className: "bb-feedback", role: "status", children: message }),
    /* @__PURE__ */ jsx6("pre", { className: "bb-pre", children: content })
  ] });
}
function JsonLine({ content, number }) {
  const parsed = useMemo2(() => parseValue(content), [content]);
  const label2 = `Line ${number}`;
  return "error" in parsed ? /* @__PURE__ */ jsx6(SourceNotice, { message: `${label2} \xB7 ${parsed.error}`, content }) : /* @__PURE__ */ jsx6(Field, { name: label2, value: parsed.value });
}
function JsonLines({ content, truncated }) {
  const [limit, setLimit] = useState6(PAGE);
  const { lines, tail } = useMemo2(() => {
    const lines2 = content.split(/\r?\n/);
    let tail2 = "";
    if (truncated || lines2[lines2.length - 1] === "") tail2 = lines2.pop() ?? "";
    return { lines: lines2, tail: tail2 };
  }, [content, truncated]);
  return /* @__PURE__ */ jsxs6("section", { className: "bb-json-view", "aria-label": "Formatted JSON Lines", children: [
    /* @__PURE__ */ jsxs6("div", { className: "bb-json-heading", children: [
      "JSON Lines ",
      /* @__PURE__ */ jsxs6("span", { className: "bb-muted", children: [
        "\xB7 ",
        countLabel(lines.length, "line"),
        truncated ? " in preview" : ""
      ] })
    ] }),
    /* @__PURE__ */ jsxs6("div", { className: "bb-json-entries", children: [
      lines.slice(0, limit).map((line, index) => /* @__PURE__ */ jsx6(JsonLine, { content: line, number: index + 1 }, index)),
      /* @__PURE__ */ jsx6(More, { remaining: lines.length - limit, onClick: () => setLimit((count) => count + PAGE) })
    ] }),
    truncated && (tail ? /* @__PURE__ */ jsx6(SourceNotice, { message: `Line ${lines.length + 1} reaches the preview limit. Showing the available source.`, content: tail }) : /* @__PURE__ */ jsx6("p", { className: "bb-feedback", role: "status", children: "This file continues beyond the preview limit." }))
  ] });
}
function JsonPreview({ content, truncated, jsonLines = false }) {
  const result = useMemo2(() => {
    if (jsonLines) return null;
    if (truncated) return { error: "This JSON preview is truncated. The available source is shown below." };
    return parseValue(content);
  }, [content, truncated, jsonLines]);
  if (!result) return /* @__PURE__ */ jsx6(JsonLines, { content, truncated });
  if ("error" in result) return /* @__PURE__ */ jsx6(SourceNotice, { message: result.error, content });
  const { value } = result;
  return /* @__PURE__ */ jsx6("section", { className: "bb-json-view", "aria-label": "Formatted JSON", children: isCollection(value) ? /* @__PURE__ */ jsxs6(Fragment5, { children: [
    /* @__PURE__ */ jsxs6("div", { className: "bb-json-heading", children: [
      Array.isArray(value) ? "Array" : "Object",
      " ",
      /* @__PURE__ */ jsxs6("span", { className: "bb-muted", children: [
        "\xB7 ",
        collectionSize(value)
      ] })
    ] }),
    /* @__PURE__ */ jsx6(Entries, { value })
  ] }) : /* @__PURE__ */ jsx6(Scalar, { value }) });
}

// src/components/MarkdownReader.tsx
import { Btn as Btn2 } from "@kirocrew/app-sdk/ui";
import { Fragment as Fragment6, useState as useState7 } from "react";
import { Fragment as Fragment7, jsx as jsx7, jsxs as jsxs7 } from "react/jsx-runtime";
function renderInline2(text) {
  const tokens = [];
  const re2 = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[([^\]]+)\]\((https?:\/\/[^)\s]+)\))/g;
  let last = 0;
  let idx = 0;
  for (const m of text.matchAll(re2)) {
    const start = m.index ?? 0;
    if (start > last) tokens.push(text.slice(last, start));
    const raw = m[0];
    if (raw.startsWith("`")) {
      tokens.push(/* @__PURE__ */ jsx7("code", { children: raw.slice(1, -1) }, idx++));
    } else if (raw.startsWith("**")) {
      tokens.push(/* @__PURE__ */ jsx7("strong", { children: raw.slice(2, -2) }, idx++));
    } else if (raw.startsWith("*")) {
      tokens.push(/* @__PURE__ */ jsx7("em", { children: raw.slice(1, -1) }, idx++));
    } else if (m[2] && m[3]) {
      tokens.push(
        /* @__PURE__ */ jsx7("a", { className: "bb-link", href: m[3], target: "_blank", rel: "noopener noreferrer", children: m[2] }, idx++)
      );
    }
    last = start + raw.length;
  }
  if (last < text.length) tokens.push(text.slice(last));
  return tokens;
}
function splitTableRow(line) {
  const trimmed = line.trim().replace(/^\|/, "").replace(/\|$/, "");
  return trimmed.split("|").map((c) => c.trim());
}
function isTableSep(line) {
  const t = line.trim();
  return t.includes("|") && /^\|?[\s:|-]+\|?$/.test(t) && t.includes("-");
}
function isHr(line) {
  return /^(\*{3,}|-{3,}|_{3,})\s*$/.test(line.trim());
}
function renderMarkdownBlocks(md) {
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  const out = [];
  let i = 0;
  let k = 0;
  while (i < lines.length) {
    const prevI = i;
    const line = lines[i];
    if (!line.trim()) {
      i++;
      continue;
    }
    if (line.trim().startsWith("```")) {
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      if (i < lines.length) i++;
      out.push(
        /* @__PURE__ */ jsx7("pre", { className: "bb-md-code", children: /* @__PURE__ */ jsx7("code", { children: codeLines.join("\n") }) }, k++)
      );
      continue;
    }
    const hm = line.match(/^(#{1,6})\s*(.*)$/);
    if (hm) {
      const lvl = Math.min(4, hm[1].length);
      const inner = renderInline2(hm[2] || "");
      if (lvl === 1) out.push(/* @__PURE__ */ jsx7("h1", { children: inner }, k++));
      else if (lvl === 2) out.push(/* @__PURE__ */ jsx7("h2", { children: inner }, k++));
      else if (lvl === 3) out.push(/* @__PURE__ */ jsx7("h3", { children: inner }, k++));
      else out.push(/* @__PURE__ */ jsx7("h4", { children: inner }, k++));
      i++;
      continue;
    }
    if (isHr(line)) {
      out.push(/* @__PURE__ */ jsx7("hr", { style: { border: "none", borderTop: "1px solid var(--bb-border)", margin: "12px 0" } }, k++));
      i++;
      continue;
    }
    if (line.includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      const headers = splitTableRow(line);
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].includes("|") && lines[i].trim() !== "") {
        rows.push(splitTableRow(lines[i]));
        i++;
      }
      out.push(
        /* @__PURE__ */ jsx7("div", { className: "bb-table-wrap", style: { margin: "10px 0" }, children: /* @__PURE__ */ jsxs7("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx7("thead", { children: /* @__PURE__ */ jsx7("tr", { children: headers.map((h2, ci2) => /* @__PURE__ */ jsx7("th", { children: renderInline2(h2) }, ci2)) }) }),
          /* @__PURE__ */ jsx7("tbody", { children: rows.map((r, ri2) => /* @__PURE__ */ jsx7("tr", { children: headers.map((_2, ci2) => /* @__PURE__ */ jsx7("td", { children: renderInline2(r[ci2] ?? "") }, ci2)) }, ri2)) })
        ] }) }, k++)
      );
      continue;
    }
    if (line.trim().startsWith(">")) {
      const qLines = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        qLines.push(lines[i].replace(/^\s*>\s?/, ""));
        i++;
      }
      out.push(/* @__PURE__ */ jsx7("blockquote", { children: renderInline2(qLines.join(" ")) }, k++));
      continue;
    }
    if (/^\s*[-*+]\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*[-*+]\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*[-*+]\s+/, ""));
        i++;
      }
      out.push(/* @__PURE__ */ jsx7("ul", { children: items.map((it, idx) => /* @__PURE__ */ jsx7("li", { children: renderInline2(it) }, idx)) }, k++));
      continue;
    }
    if (/^\s*\d+\.\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*\d+\.\s+/, ""));
        i++;
      }
      out.push(/* @__PURE__ */ jsx7("ol", { children: items.map((it, idx) => /* @__PURE__ */ jsx7("li", { children: renderInline2(it) }, idx)) }, k++));
      continue;
    }
    const pLines = [];
    while (i < lines.length && lines[i].trim() !== "" && !lines[i].trim().startsWith("```") && !/^#{1,6}\s*/.test(lines[i]) && !isHr(lines[i]) && !lines[i].trim().startsWith(">") && !/^\s*[-*+]\s+/.test(lines[i]) && !/^\s*\d+\.\s+/.test(lines[i]) && !(lines[i].includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1]))) {
      pLines.push(lines[i]);
      i++;
    }
    if (i === prevI) {
      pLines.push(lines[i]);
      i++;
    }
    out.push(
      /* @__PURE__ */ jsx7("p", { children: pLines.map((pl, idx) => /* @__PURE__ */ jsxs7(Fragment6, { children: [
        idx > 0 && " ",
        renderInline2(pl)
      ] }, idx)) }, k++)
    );
  }
  return out;
}
function MarkdownReader({ content, relPath, publicSafe, truncated = false, onStageExport, pipelineBusy }) {
  const [rawMode, setRawMode] = useState7(false);
  const [copyStatus, setCopyStatus] = useState7("idle");
  const [exportTarget, setExportTarget] = useState7("hf");
  const isMarkdown = !relPath || /\.(md|mdx)$/i.test(relPath);
  const jsonLines = /\.jsonl$/i.test(relPath ?? "");
  const isJson = jsonLines || /\.json$/i.test(relPath ?? "");
  async function copyContent() {
    try {
      await navigator.clipboard.writeText(content);
      setCopyStatus("copied");
    } catch {
      setCopyStatus("failed");
    }
    window.setTimeout(() => setCopyStatus("idle"), 1800);
  }
  return /* @__PURE__ */ jsxs7("div", { className: "bb-stack", style: { gap: 10 }, children: [
    /* @__PURE__ */ jsxs7("div", { className: "bb-reader-tools", children: [
      /* @__PURE__ */ jsx7("span", { className: "bb-muted", children: publicSafe ? "Redacted preview" : "Internal preview" }),
      /* @__PURE__ */ jsxs7("div", { className: "bb-row", children: [
        (isMarkdown || isJson) && /* @__PURE__ */ jsxs7("button", { type: "button", className: "bb-chip", "aria-pressed": rawMode, onClick: () => setRawMode((v2) => !v2), children: [
          rawMode ? /* @__PURE__ */ jsx7(CodeXml, { "aria-hidden": "true", size: 15 }) : isJson ? /* @__PURE__ */ jsx7(Braces, { "aria-hidden": "true", size: 15 }) : /* @__PURE__ */ jsx7(FileText, { "aria-hidden": "true", size: 15 }),
          rawMode ? "Show formatted" : "Show source"
        ] }),
        /* @__PURE__ */ jsxs7(Btn2, { onClick: () => void copyContent(), children: [
          /* @__PURE__ */ jsx7(Copy, { "aria-hidden": "true", size: 15 }),
          /* @__PURE__ */ jsx7("span", { "aria-live": "polite", children: copyStatus === "copied" ? "Copied" : copyStatus === "failed" ? "Clipboard blocked" : "Copy" })
        ] }),
        onStageExport && /* @__PURE__ */ jsxs7(Fragment7, { children: [
          /* @__PURE__ */ jsxs7(
            "select",
            {
              className: "bb-select",
              "aria-label": "Reader export target",
              value: exportTarget,
              onChange: (e) => setExportTarget(e.target.value),
              children: [
                /* @__PURE__ */ jsx7("option", { value: "hf", children: "Hugging Face card" }),
                /* @__PURE__ */ jsx7("option", { value: "paper", children: "Paper" }),
                /* @__PURE__ */ jsx7("option", { value: "linkedin", children: "LinkedIn" })
              ]
            }
          ),
          /* @__PURE__ */ jsxs7(Btn2, { disabled: !!pipelineBusy, onClick: () => onStageExport(exportTarget), children: [
            /* @__PURE__ */ jsx7(FileDown, { "aria-hidden": "true", size: 15 }),
            pipelineBusy?.startsWith("export-") ? "Staging\u2026" : "Stage draft"
          ] })
        ] })
      ] })
    ] }),
    truncated && (rawMode || !isJson) && /* @__PURE__ */ jsx7("p", { role: "status", className: "bb-muted", children: "Showing the available portion of this file." }),
    isJson && !rawMode ? /* @__PURE__ */ jsx7(JsonPreview, { content, truncated, jsonLines }) : rawMode || !isMarkdown ? /* @__PURE__ */ jsx7("pre", { className: "bb-pre", children: content }) : /* @__PURE__ */ jsx7("div", { className: "bb-md-surface", children: renderMarkdownBlocks(content) })
  ] });
}

// src/components/NotebookWorkbench.tsx
import { jsx as jsx8, jsxs as jsxs8 } from "react/jsx-runtime";
var route2 = `${API}/fusion/pipeline/notebook`;
var emptyThread = { draft: "", exchanges: [] };
function NotebookWorkbench({ visible, activeProject }) {
  const api = useAppApi5();
  const apiRef = useRef5(api);
  apiRef.current = api;
  const scope = `campaign:${activeProject ?? ""}`;
  const [threads, setThreads] = useState8({});
  const thread = threads[scope] ?? emptyThread;
  const pending2 = useRef5(/* @__PURE__ */ new Set());
  const [status, setStatus] = useState8();
  const [statusError, setStatusError] = useState8("");
  const historyPosition = useRef5(null);
  const draftBeforeHistory = useRef5("");
  const feed = useRef5(null);
  const input = useRef5(null);
  const follow = useRef5(true);
  const busy = thread.exchanges.some((exchange) => !exchange.answer);
  useEffect5(() => {
    if (!visible) return;
    let active = true;
    setStatus(void 0);
    setStatusError("");
    void apiRef.current.get(route2).then((result) => {
      if (active) setStatus(result);
    }).catch((error) => {
      if (active) setStatusError(error instanceof Error ? error.message : String(error));
    });
    return () => {
      active = false;
    };
  }, [visible]);
  useEffect5(() => {
    historyPosition.current = null;
    follow.current = true;
  }, [scope]);
  useEffect5(() => {
    if (visible && follow.current && feed.current) feed.current.scrollTop = feed.current.scrollHeight;
  }, [visible, thread.exchanges]);
  function setDraft(draft) {
    setThreads((previous) => ({ ...previous, [scope]: { ...previous[scope] ?? emptyThread, draft } }));
  }
  async function ask() {
    const question = thread.draft.trim();
    if (!visible || !activeProject || !question || pending2.current.has(scope)) return;
    historyPosition.current = null;
    follow.current = true;
    pending2.current.add(scope);
    setThreads((previous) => ({
      ...previous,
      [scope]: { draft: "", exchanges: [...previous[scope]?.exchanges ?? [], { question }] }
    }));
    let answer;
    try {
      answer = await apiRef.current.post(`${route2}/ask`, { question, experiment_id: activeProject }) ?? { error: "The notebook returned no answer." };
    } catch (error) {
      answer = { error: error instanceof Error ? error.message : String(error) };
    } finally {
      pending2.current.delete(scope);
    }
    setThreads((previous) => {
      const current = previous[scope];
      return {
        ...previous,
        [scope]: { ...current, exchanges: [...current.exchanges.slice(0, -1), { question, answer }] }
      };
    });
  }
  function recall(previous) {
    const exchanges = thread.exchanges;
    if (!exchanges.length || !previous && historyPosition.current === null) return;
    if (historyPosition.current === null) draftBeforeHistory.current = thread.draft;
    const index = Math.max(0, Math.min(exchanges.length, (historyPosition.current ?? exchanges.length) + (previous ? -1 : 1)));
    historyPosition.current = index === exchanges.length ? null : index;
    setDraft(index === exchanges.length ? draftBeforeHistory.current : exchanges[index].question);
  }
  const notebook = status?.notebook;
  return /* @__PURE__ */ jsxs8("section", { id: "bb-research-notebook", className: "bb-hw-body bb-notebook-workbench", hidden: !visible, "aria-label": "Research notebook", children: [
    /* @__PURE__ */ jsxs8(
      "div",
      {
        className: "bb-chat-feed",
        ref: feed,
        role: "log",
        "aria-label": "Notebook answers",
        "aria-live": "polite",
        "aria-busy": busy,
        onScroll: (event) => {
          const element = event.currentTarget;
          follow.current = element.scrollHeight - element.scrollTop - element.clientHeight < 60;
        },
        children: [
          !thread.exchanges.length && /* @__PURE__ */ jsxs8("div", { className: "bb-drawer-empty", children: [
            /* @__PURE__ */ jsx8("span", { className: "bb-hw-view-icon", "aria-hidden": "true", children: /* @__PURE__ */ jsx8(BookOpen, { size: 26, strokeWidth: 1.5 }) }),
            /* @__PURE__ */ jsx8("h3", { children: "Research notebook" }),
            /* @__PURE__ */ jsx8("p", { children: activeProject ? "Ask about this campaign\u2019s local documents and inspect the sources used in the answer." : "Select a campaign to search its research documents." })
          ] }),
          thread.exchanges.map(({ question, answer }, index) => {
            const sources = Array.isArray(answer?.sources) ? answer.sources.filter((source) => typeof source?.title === "string" && typeof source.excerpt === "string") : [];
            const citations = Array.isArray(answer?.citations) ? answer.citations.filter((citation) => typeof citation === "string") : [];
            return /* @__PURE__ */ jsxs8("div", { className: "bb-notebook-exchange", children: [
              /* @__PURE__ */ jsxs8("div", { className: "bb-msg user", children: [
                /* @__PURE__ */ jsx8("div", { className: "bb-msg-meta", children: "You" }),
                /* @__PURE__ */ jsx8("div", { children: question })
              ] }),
              answer && /* @__PURE__ */ jsxs8("div", { className: "bb-msg assistant", children: [
                /* @__PURE__ */ jsx8("div", { className: "bb-msg-meta", children: answer.error ? "Notebook" : answer.mode === "grounded-local-hub" ? "Local model \xB7 grounded answer" : "Local source index" }),
                /* @__PURE__ */ jsx8("div", { className: "bb-md-surface bb-notebook-answer", children: renderMarkdownBlocks(answer.answer || answer.error || "No answer was returned.") }),
                Boolean(sources.length || citations.length) && /* @__PURE__ */ jsxs8("div", { className: "bb-notebook-sources", "aria-label": "Answer sources", children: [
                  /* @__PURE__ */ jsx8("strong", { children: "Sources" }),
                  sources.length ? sources.map((source, sourceIndex) => /* @__PURE__ */ jsxs8("details", { className: "bb-hw-tools", children: [
                    /* @__PURE__ */ jsx8("summary", { children: source.title }),
                    source.rel_path && /* @__PURE__ */ jsx8("small", { children: source.rel_path }),
                    /* @__PURE__ */ jsx8("div", { className: "bb-md-surface bb-notebook-answer", children: renderMarkdownBlocks(source.excerpt) })
                  ] }, sourceIndex)) : /* @__PURE__ */ jsx8("ul", { children: citations.map((citation, citationIndex) => /* @__PURE__ */ jsx8("li", { children: citation }, citationIndex)) })
                ] })
              ] })
            ] }, index);
          })
        ]
      }
    ),
    /* @__PURE__ */ jsx8("div", { className: "bb-drawer-composer", children: /* @__PURE__ */ jsxs8("form", { onSubmit: (event) => {
      event.preventDefault();
      input.current?.focus();
      void ask();
    }, children: [
      /* @__PURE__ */ jsx8(
        "textarea",
        {
          className: "bb-input",
          ref: input,
          "aria-label": "Notebook question",
          placeholder: "Ask the notebook\u2026",
          maxLength: 4e3,
          autoComplete: "off",
          rows: 1,
          value: thread.draft,
          onChange: (event) => {
            historyPosition.current = null;
            setDraft(event.target.value);
          },
          onKeyDown: (event) => {
            if (event.nativeEvent.isComposing || event.shiftKey) return;
            if (event.key === "Enter") {
              event.preventDefault();
              void ask();
            }
            if (event.key === "ArrowUp" && event.currentTarget.selectionStart === 0 || event.key === "ArrowDown" && event.currentTarget.selectionEnd === thread.draft.length && historyPosition.current !== null) {
              if (!thread.exchanges.length) return;
              event.preventDefault();
              recall(event.key === "ArrowUp");
            }
          }
        }
      ),
      /* @__PURE__ */ jsx8("div", { className: "bb-hw-composer-bar", children: /* @__PURE__ */ jsx8(
        "button",
        {
          type: "submit",
          className: "bb-send-btn primary bb-hw-send",
          "aria-label": "Ask notebook",
          title: "Ask notebook",
          disabled: !activeProject || busy || !thread.draft.trim(),
          children: /* @__PURE__ */ jsx8(ArrowUp, { size: 19, "aria-hidden": "true" })
        }
      ) })
    ] }) }),
    /* @__PURE__ */ jsxs8("footer", { className: "bb-drawer-footer", children: [
      /* @__PURE__ */ jsx8("span", { className: "bb-hw-receipt", role: "status", children: busy ? "Searching campaign sources\u2026" : "" }),
      /* @__PURE__ */ jsxs8("span", { className: "bb-hw-services", children: [
        /* @__PURE__ */ jsx8("span", { children: statusError || (status ? status.local_models_available ? "Local model available" : "Local source index" : "Checking local sources\u2026") }),
        notebook?.drive === "synced" && /* @__PURE__ */ jsx8("span", { children: "Drive source synced" }),
        notebook?.notebook === "verified" && /* @__PURE__ */ jsx8("span", { children: "NotebookLM import verified" }),
        notebook?.notebook === "unverified" && /* @__PURE__ */ jsx8("span", { children: "NotebookLM import unverified" }),
        notebook?.url && /^https:\/\/notebook(?:lm)?\.google\.com\//.test(notebook.url) && /* @__PURE__ */ jsxs8("a", { className: "bb-hw-text-button", href: notebook.url, target: "_blank", rel: "noreferrer", children: [
          "Open NotebookLM ",
          /* @__PURE__ */ jsx8(ExternalLink, { size: 12, "aria-hidden": "true" })
        ] })
      ] })
    ] })
  ] });
}

// src/components/harknessWorkbenchStyles.ts
var HARKNESS_WORKBENCH_CSS = `
.bb-cli-drawer[data-hd-view] {
  --hd-gutter: clamp(14px, 2vw, 22px);
  width: min(516px, calc(100vw - 32px)); padding: 0; gap: 0; overflow: hidden;
  font-family: inherit;
}
.bb-cli-drawer[data-hd-view]:focus { outline: none; }
.bb-cli-drawer[data-hd-view] button { font-family: inherit; }
.bb-cli-drawer[data-hd-view] :where(button, select, textarea, a, summary):focus-visible {
  outline: 2px solid var(--hd-accent); outline-offset: -2px;
}
.bb-cli-drawer[data-hd-view] button:disabled { opacity: .48; cursor: not-allowed; }
.bb-cli-drawer svg { flex: 0 0 auto; vertical-align: middle; }
.bb-cli-drawer[data-hd-view] .bb-drawer-header { gap: 0; }
.bb-cli-drawer .bb-drawer-heading { flex-wrap: nowrap; gap: 12px; padding: 18px var(--hd-gutter) 16px; }
.bb-hw-mark, .bb-hw-view-icon { display: grid; place-items: center; flex: 0 0 auto; background: var(--hd-sage); color: var(--hd-accent); }
.bb-hw-mark { width: 40px; height: 40px; border-radius: 12px; }
.bb-hw-identity { flex: 1; min-width: 0; }
.bb-hw-identity h2 { margin: 0; color: var(--hd-text); font: 500 23px/1.1 Georgia, serif; letter-spacing: -.035em; }
.bb-cli-drawer .bb-drawer-caption { display: flex; align-items: center; gap: 5px; margin-top: 3px; font-size: 11.5px; line-height: 1.4; }
.bb-drawer-actions { flex: 0 0 auto; }
.bb-cli-drawer :is(.bb-hw-icon, .bb-hw-tab, .bb-hw-shortcut, .bb-hw-text-button) {
  appearance: none; display: inline-flex; align-items: center; justify-content: center; gap: 7px;
  min-width: 0; border: 0; background: transparent; color: var(--hd-muted); cursor: pointer; font-size: 13px;
}
.bb-cli-drawer .bb-hw-icon { width: 33px; height: 33px; padding: 0; border-radius: 8px; }
.bb-cli-drawer :is(.bb-hw-icon,.bb-hw-text-button,.bb-hw-tab):hover:not(:disabled) { background: var(--hd-sage); color: var(--hd-text); }
.bb-cli-drawer[data-hd-view] .bb-drawer-modes {
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 2px; padding: 0 var(--hd-gutter); border-bottom: 1px solid var(--hd-border);
}
.bb-cli-drawer .bb-hw-tab { position: relative; min-height: 42px; padding: 4px 2px; border-radius: 6px 6px 0 0; font-size: 12.5px; font-weight: 500; }
.bb-cli-drawer .bb-hw-tab[aria-pressed="true"] { color: var(--hd-text); }
.bb-hw-tab[aria-pressed="true"]::after { content: ''; position: absolute; inset: auto 8px -1px; border-bottom: 2px solid var(--hd-accent); }
.bb-cli-drawer .bb-drawer-session { flex-wrap: nowrap; gap: 5px; padding: 5px var(--hd-gutter); border-bottom: 1px solid var(--hd-border); color: var(--hd-muted); }
.bb-cli-drawer .bb-drawer-session select { flex: 1 1 0; min-height: 33px; border: 0; background: transparent; white-space: nowrap; text-overflow: ellipsis; }
.bb-cli-drawer select option, .bb-cli-drawer select optgroup { background: var(--hd-card); color: var(--hd-text); }
.bb-cli-drawer .bb-chat-feed {
  align-content: start; gap: 12px; padding: 17px var(--hd-gutter); border: 0; border-radius: 0; background: var(--hd-bg);
  min-width: 0; min-height: 0; overscroll-behavior: contain; scrollbar-width: thin; scrollbar-color: var(--hd-border) transparent;
}
.bb-cli-drawer .bb-drawer-empty { padding: clamp(8px, 4vh, 34px) 2px 6px; min-width: 0; }
.bb-hw-view-icon { width: 44px; height: 44px; border-radius: 13px; margin-bottom: 15px; }
.bb-drawer-empty h3 { margin: 0; color: var(--hd-text); font: 500 clamp(23px, 3vw, 28px)/1.16 Georgia, serif; letter-spacing: -.035em; }
.bb-cli-drawer .bb-drawer-empty p { max-width: 42ch; margin: 8px 0 18px; font-size: 13px; line-height: 1.55; }
.bb-hw-shortcuts { display: flex; flex-wrap: wrap; gap: 6px; }
.bb-cli-drawer .bb-hw-shortcut { justify-content: flex-start; min-height: 35px; padding: 6px 10px; border: 1px solid var(--hd-border); border-radius: 8px; color: var(--hd-text); background: var(--hd-card); font-size: 12px; }
.bb-cli-drawer .bb-hw-shortcut:hover { border-color: var(--hd-accent); }
.bb-hw-shortcut svg { color: var(--hd-accent); }
.bb-cli-drawer .bb-hw-text-button { min-height: 32px; padding: 5px 7px; border-radius: 7px; font-size: 12px; }
.bb-drawer-empty .bb-hw-text-button { margin-top: 10px; }
.bb-cli-drawer .bb-msg { min-width: 0; font-size: 13.5px; padding: 10px 12px; }
.bb-cli-drawer .bb-msg.assistant { border: 0; padding-inline: 1px; background: transparent; }
.bb-cli-drawer .bb-msg-meta { margin-bottom: 5px; font: inherit; font-size: 11px; font-weight: 600; line-height: 1.4; }
.bb-hw-note { margin: 0; color: var(--hd-muted); font-size: 12px; line-height: 1.45; }
.bb-hw-toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.bb-hw-toolbar > strong { margin-right: auto; }
.bb-hw-tools, .bb-hw-approval, .bb-hw-run {
  display: grid; gap: 8px; min-width: 0; padding: 11px 13px; border: 1px solid var(--hd-border); border-radius: 10px; background: var(--hd-card); font-size: 13px;
}
.bb-hw-tools[open] > summary { margin-bottom: 8px; }
.bb-hw-tools summary, .bb-hw-approval summary { cursor: pointer; overflow-wrap: anywhere; }
.bb-hw-tools summary span, .bb-hw-run > p { color: var(--hd-muted); }
.bb-hw-tools summary span { margin-left: 6px; font-variant-numeric: tabular-nums; }
.bb-hw-run p { margin: 0; overflow-wrap: anywhere; white-space: pre-wrap; }
.bb-hw-run-title { display: inline-flex; align-items: center; gap: 7px; }
.bb-hw-dot, .bb-hw-health i { display: inline-block; flex: 0 0 auto; width: 6px; height: 6px; border-radius: 50%; background: var(--hd-accent); }
.bb-hw-approval { border-color: var(--hd-accent); }
.bb-hw-approval pre, .bb-hw-activity pre { max-height: 180px; margin: 0; padding: 6px; overflow: auto; white-space: pre-wrap; overflow-wrap: anywhere; border-radius: 7px; background: var(--hd-surface); font: 12px/1.5 ui-monospace, monospace; }
.bb-hw-activity { display: grid; gap: 6px; margin: 0; padding: 0 0 0 19px; }
.bb-hw-activity li > strong { display: block; margin-bottom: 4px; }
.bb-hw-toolbar :is(.bb-send-btn,.bb-drawer-close) { display: inline-flex; align-items: center; gap: 6px; width: auto; min-width: 0; min-height: 32px; }
.bb-cli-drawer[data-hd-view] .bb-drawer-composer { padding: 6px var(--hd-gutter) 0; background: var(--hd-bg); }
.bb-cli-drawer .bb-drawer-composer form {
  display: grid; min-width: 0; gap: 0; padding: 4px; border: 1px solid var(--hd-border); border-radius: 15px; background: var(--hd-card);
}
.bb-cli-drawer .bb-drawer-composer form:focus-within { border-color: var(--hd-accent); }
.bb-cli-drawer .bb-drawer-composer textarea { width: 100%; min-height: 47px; max-height: min(105px, 15dvh); padding: 10px; border: 0; border-radius: 10px; background: transparent; color: var(--hd-text); font-family: inherit; font-size: 14px; line-height: 1.5; }
.bb-cli-drawer .bb-drawer-composer textarea::placeholder { color: var(--hd-muted); opacity: 1; }
.bb-hw-composer-bar { display: flex; align-items: center; gap: 8px; padding: 3px 4px; min-width: 0; }
.bb-hw-controls { flex: 1; min-width: 0; display: flex; align-items: end; gap: 5px; }
.bb-cli-drawer .bb-hw-controls label { display: grid; min-width: 0; gap: 1px; color: var(--hd-muted); font-weight: 500; line-height: 1.3; font-size: 10px; padding: 3px 4px; }
.bb-cli-drawer .bb-hw-controls .bb-hw-model { flex: 1; }
.bb-cli-drawer .bb-hw-controls select { cursor: pointer; min-width: 0; width: 100%; max-width: 100%; margin: 0; border: 0; border-radius: 4px; background: transparent; color: var(--hd-text); font: inherit; font-size: 12px; min-height: 25px; padding: 1px 0; text-overflow: ellipsis; }
.bb-cli-drawer .bb-hw-controls select:focus-visible { outline: 2px solid var(--hd-accent); outline-offset: 1px; }
.bb-cli-drawer .bb-hw-controls label:focus-within, .bb-cli-drawer .bb-hw-controls label:hover { background: var(--hd-sage); border-radius: 6px; }
.bb-hw-context { margin: 0 2px 2px; display: flex; align-items: center; gap: 5px; font-size: 11px; color: var(--hd-muted); overflow-wrap: anywhere; }
.bb-cli-drawer .bb-hw-send { display: grid; place-items: center; flex-shrink: 0; width: 34px; min-width: 34px; height: 34px; margin-left: auto; padding: 0; border-radius: 9px; }
.bb-hw-notice { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 5px 8px 5px 10px; max-height: 17dvh; overflow-y: auto; background: var(--hd-sage); color: var(--hd-text); border-radius: 8px; overflow-wrap: anywhere; font-size: 12px; }
.bb-cli-drawer .bb-slash-menu { left: var(--hd-gutter); right: var(--hd-gutter); width: auto; max-height: min(215px, 35dvh); }
.bb-cli-drawer .bb-drawer-footer { padding: 4px var(--hd-gutter) max(6px, env(safe-area-inset-bottom)); gap: 2px 8px; font-size: 11px; }
.bb-hw-receipt:empty { display: none; }
.bb-hw-services { margin-left: auto; display: flex; gap: 10px; align-items: center; }
.bb-hw-health, .bb-hw-health a { display: inline-flex; align-items: center; gap: 4px; color: var(--hd-muted); }
.bb-hw-health[data-online="true"] i { background: var(--hd-accent); }
.bb-hw-health:not([data-online="true"]) i { border: 1px solid var(--hd-muted); background: transparent; }
.bb-cli-drawer .bb-drawer-footer .bb-hw-icon { width: 29px; height: 29px; }
.bb-cli-drawer[data-hd-view="terminal"] { width: min(900px, calc(100vw - 32px)); grid-template-rows: auto minmax(0, 1fr) auto; }
.bb-hw-terminal { display: grid; grid-template-rows: auto minmax(0, 1fr) auto; gap: 8px; min-width: 0; min-height: 0; padding: 12px var(--hd-gutter) 4px; }
.bb-hw-terminal-bar > strong { display: inline-flex; align-items: center; gap: 7px; font-size: 13px; }
.bb-hw-terminal-screen { position: relative; min-width: 0; min-height: 0; }
.bb-hw-terminal-viewport { height: 100%; overflow: hidden; border: 1px solid var(--hd-border); border-radius: 10px; background: var(--hd-bg); padding: 5px; }
.bb-hw-terminal-viewport > .xterm { height: 100%; }
.bb-hw-terminal-viewport:focus-within { border-color: var(--hd-accent); }
.bb-hw-terminal-empty { position: absolute; inset: 1px; border-radius: 9px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; pointer-events: none; color: var(--hd-muted); background: var(--hd-surface); font: 12px/1.4 ui-monospace, monospace; }
@media (max-width: 768px) {
  .bb-cli-drawer[data-hd-view] { top: 0; left: 0; right: 0; bottom: 0; width: 100%; height: 100dvh; max-height: 100dvh; border: 0; border-radius: 0; padding-top: env(safe-area-inset-top); }
  .bb-cli-drawer .bb-hw-icon, .bb-cli-drawer .bb-drawer-footer .bb-hw-icon, .bb-cli-drawer .bb-hw-send { min-width: 44px; min-height: 44px; }
  .bb-cli-drawer :is(.bb-hw-tab,.bb-hw-shortcut,.bb-hw-text-button,.bb-hw-toolbar button) { min-height: 44px; }
}
@media (max-width: 460px) {
  .bb-cli-drawer .bb-hw-tab { gap: 4px; font-size: 11.5px; }
  .bb-cli-drawer .bb-drawer-heading { padding-block: 10px; gap: 8px; }
  .bb-drawer-actions { gap: 0; }
}
@media (max-height: 520px) {
  .bb-cli-drawer .bb-drawer-heading { padding-block: 4px; }
  .bb-cli-drawer .bb-drawer-session { padding-block: 1px; }
}

.bb-shell[data-assistant-open="true"] { grid-template-columns: minmax(0, 1fr) auto; gap: 12px; align-items: start; }
.bb-main { container-type: inline-size; container-name: bench-main; align-content: start; }
@container bench-main (max-width: 760px) {
  .bb-split, .bb-research-layout, .bb-research-phases { grid-template-columns: minmax(0, 1fr); }
}
.bb-cli-drawer.bb-assistant-panel[data-hd-view] {
  position: sticky; inset: 12px auto auto; z-index: 4; width: var(--panel-width); height: calc(100dvh - var(--panel-headroom, 42px));
  max-height: calc(100dvh - 12px); grid-template-rows: auto minmax(0, 1fr); border: 1px solid var(--hd-border); border-radius: 14px;
  box-shadow: none; overflow: visible; min-width: 0; align-self: start; container: bench-assistant / inline-size; animation: none;
}
.bb-cli-drawer.bb-assistant-panel[hidden] { display: none; }
.bb-cli-drawer.bb-assistant-panel[data-narrow="true"] {
  position: fixed; inset: auto auto 0 var(--panel-mobile-left); width: var(--panel-mobile-width); height: min(80dvh, 760px); max-height: 100dvh; border-radius: 16px 16px 0 0;
  z-index: 50; box-shadow: 0 -3px 14px #14171316; padding-bottom: env(safe-area-inset-bottom);
}
.bb-cli-drawer.bb-assistant-panel[data-narrow="true"] .bb-panel-handle { display: none; }
.bb-shell:has(.bb-assistant-panel[data-narrow="true"]) { grid-template-columns: minmax(0, 1fr); gap: 0; }
.bb-panel-handle { position: absolute; inset: 8px auto 8px -7px; width: 13px; z-index: 2; cursor: col-resize; touch-action: none; }
.bb-panel-handle::after { content: ''; position: absolute; top: calc(50% - 19px); left: 5px; width: 3px; height: 38px; border-radius: 3px; background: var(--hd-border); }
.bb-panel-handle:is(:hover,:focus-visible)::after { background: var(--hd-accent); }
.bb-assistant-panel > .bb-drawer-heading { border-bottom: 1px solid var(--hd-border); padding: 13px var(--hd-gutter); overflow: hidden; }
.bb-panel-provider { display: inline-flex; align-items: center; position: relative; max-width: 100%; }
.bb-cli-drawer .bb-panel-provider select { appearance: none; margin: 0; padding: 2px 22px 2px 0; width: auto; min-height: 31px; border: 0; background: none; font: 500 21px/1.1 Georgia, serif; cursor: pointer; }
.bb-panel-provider select { max-width:100%; text-overflow:ellipsis; }
.bb-assistant-panel .bb-drawer-caption span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.bb-panel-provider svg { position: absolute; right: 3px; pointer-events: none; color: var(--hd-muted); }
.bb-hw-body { min-height: 0; min-width: 0; overflow: hidden; display: grid; grid-template-rows: auto minmax(0,1fr) auto auto; }
.bb-assistant-panel > [hidden] { display: none; }
.bb-cli-drawer .bb-hw-icon[aria-pressed="true"] { color: var(--hd-text); background: var(--hd-sage); }
.bb-hw-body.bb-notebook-workbench { grid-template-rows: minmax(0,1fr) auto auto; }
.bb-notebook-exchange { display: grid; gap: 8px; }
.bb-hw-body[data-mode="terminal"] { grid-template-rows: auto minmax(0,1fr) auto; }
.bb-hw-workspace { display: flex; align-items: center; gap: 5px; padding: 7px var(--hd-gutter) 0; font-size: 11px; color: var(--hd-muted); overflow-wrap: anywhere; }
.bb-hw-body .bb-drawer-session { min-width: 0; }
.bb-hw-body .bb-msg { overflow-wrap: anywhere; }
.bb-cli-drawer .bb-notebook-answer { min-width: 0; margin: 0; max-height: none; overflow: visible; padding: 0; border: 0; background: transparent; color: var(--hd-text); font-size: 13.5px; }
.bb-notebook-answer .bb-table-wrap { max-width: 100%; overflow-x: auto; }
.bb-notebook-answer .bb-table td { color: var(--hd-text); }
.bb-notebook-workbench .bb-hw-services { flex-wrap: wrap; column-gap: 10px; row-gap: 4px; }
.bb-notebook-workbench .bb-hw-services a { white-space: nowrap; }
.bb-notebook-sources { display: grid; gap: 6px; margin-top: 12px; color: var(--hd-muted); font-size: 12px; }
.bb-notebook-sources small { display: block; margin-block: 4px; overflow-wrap: anywhere; }
.bb-notebook-sources ul { padding-left: 1.2em; margin: 0; }
.bb-conductor { display: flex; flex-direction: column; min-height: 0; min-width: 0; overflow: hidden; border-radius: 0 0 14px 14px; }
.bb-conductor .bb-conductor-start { overflow: auto; padding: 24px var(--hd-gutter); }
@container bench-assistant (max-width: 370px) {
  .bb-assistant-panel .bb-hw-mark { display:none; }
  .bb-assistant-panel .bb-drawer-heading { gap:6px; padding-inline:12px; }
  .bb-assistant-panel .bb-panel-provider select { font-size:18px; }
  .bb-assistant-panel .bb-drawer-modes { padding-inline:5px; }
  .bb-assistant-panel .bb-hw-tab { flex-direction:column; gap:3px; font-size:11.5px; line-height:1.2; min-height:46px; }
}
.bb-conductor .bb-conductor-feedback { flex-wrap: wrap; }
.bb-conductor a.bb-hw-shortcut { text-decoration: none; }
.bb-conductor .bb-hw-notice { margin: 8px var(--hd-gutter); flex-shrink: 0; }
`;

// src/components/AssistantDrawer.tsx
import { Fragment as Fragment8, jsx as jsx9, jsxs as jsxs9 } from "react/jsx-runtime";
var providers = {
  harkness: { name: "Harkness RSI", icon: Layers },
  "harkness-antigravity": { name: "Harkness \xB7 Antigravity cloud", icon: Layers },
  antigravity: { name: "Antigravity CLI", icon: Terminal },
  conductor: { name: "KiroCrew Conductor", icon: MessageSquare }
};
var widthKey = "research-bench.assistant.width";
function AssistantDrawer({ open, provider, harknessEnabled, selectProvider, notebookOpen, onToggleNotebook, activeProject, campaignName, theme, onToggleTheme, onClose, draftRequest }) {
  const providerSelect = useRef6(null);
  const panel = useRef6(null);
  const drag = useRef6(null);
  const [width, setWidth] = useState9(() => {
    try {
      return Math.max(320, Math.min(1200, Number(localStorage.getItem(widthKey)) || 476));
    } catch {
      return 476;
    }
  });
  const [maximum, setMaximum] = useState9(1e3);
  const [headroom, setHeadroom] = useState9(40);
  const [mobileBounds, setMobileBounds] = useState9(null);
  const ProviderIcon = providers[provider].icon;
  const renderedWidth = Math.min(width, maximum);
  useEffect6(() => {
    if (!open || !panel.current?.parentElement) return;
    const shell = panel.current.parentElement;
    const measure = () => {
      const bounds = shell.getBoundingClientRect();
      setMaximum(Math.max(320, Math.min(1200, Math.floor(bounds.width - 332))));
      if (bounds.width < 700) {
        setMobileBounds((previous) => previous?.left === bounds.left && previous.width === bounds.width ? previous : { left: bounds.left, width: bounds.width });
      } else {
        setMobileBounds(null);
      }
      setHeadroom(Math.max(12, Math.ceil(panel.current?.getBoundingClientRect().top || 0)) + 12);
    };
    if (!panel.current.contains(document.activeElement)) providerSelect.current?.focus({ preventScroll: true });
    const observer = new ResizeObserver(measure);
    observer.observe(shell);
    measure();
    window.addEventListener("resize", measure);
    window.addEventListener("scroll", measure, true);
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", measure);
      window.removeEventListener("scroll", measure, true);
    };
  }, [open]);
  const resize = (next) => {
    const value = Math.max(320, Math.min(maximum, Math.round(next)));
    setWidth(value);
    try {
      localStorage.setItem(widthKey, String(value));
    } catch {
    }
  };
  const themeAction = theme === "night" ? "Switch to Pearl theme" : "Switch to Night theme";
  return /* @__PURE__ */ jsxs9(Fragment8, { children: [
    /* @__PURE__ */ jsx9("style", { children: HARKNESS_WORKBENCH_CSS }),
    /* @__PURE__ */ jsxs9(
      "aside",
      {
        ref: panel,
        hidden: !open,
        className: "bb-cli-drawer bb-assistant-panel",
        "data-hd-view": provider,
        "data-hd-theme": theme === "pearl" ? "grimoire" : "nocturne",
        "data-narrow": Boolean(mobileBounds),
        style: {
          "--panel-width": renderedWidth + "px",
          "--panel-headroom": headroom + "px",
          "--panel-mobile-left": mobileBounds && mobileBounds.left + "px",
          "--panel-mobile-width": mobileBounds && mobileBounds.width + "px"
        },
        "aria-label": "Bench assistant",
        id: "bb-assistant-panel",
        onKeyDown: (e) => {
          if (e.key === "Escape" && !e.defaultPrevented) {
            e.preventDefault();
            onClose();
          }
        },
        children: [
          /* @__PURE__ */ jsx9(
            "div",
            {
              role: "separator",
              "aria-label": "Resize assistant panel",
              "aria-orientation": "vertical",
              "aria-valuemin": 320,
              "aria-valuemax": maximum,
              "aria-valuenow": renderedWidth,
              tabIndex: 0,
              className: "bb-panel-handle",
              onPointerDown: (e) => {
                if (e.button !== 0) return;
                drag.current = { x: e.clientX, width: renderedWidth };
                e.currentTarget.setPointerCapture(e.pointerId);
              },
              onPointerMove: (e) => {
                if (drag.current) resize(drag.current.width + drag.current.x - e.clientX);
              },
              onLostPointerCapture: () => {
                drag.current = null;
              },
              onKeyDown: (e) => {
                if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
                e.preventDefault();
                resize(e.key === "Home" ? 320 : e.key === "End" ? maximum : renderedWidth + (e.key === "ArrowLeft" ? 24 : -24));
              }
            }
          ),
          /* @__PURE__ */ jsxs9("header", { className: "bb-drawer-heading", children: [
            /* @__PURE__ */ jsx9("span", { className: "bb-hw-mark", "aria-hidden": "true", children: /* @__PURE__ */ jsx9(ProviderIcon, { size: 22, strokeWidth: 1.6 }) }),
            /* @__PURE__ */ jsxs9("div", { className: "bb-hw-identity", children: [
              /* @__PURE__ */ jsxs9("div", { className: "bb-panel-provider", children: [
                /* @__PURE__ */ jsx9("select", { ref: providerSelect, value: provider, "aria-label": "Assistant provider", onChange: (e) => selectProvider(e.target.value), children: Object.entries(providers).filter(([id]) => !id.startsWith("harkness") || harknessEnabled).map(([id, item]) => /* @__PURE__ */ jsx9("option", { value: id, children: item.name }, id)) }),
                /* @__PURE__ */ jsx9(ChevronDown, { size: 16, "aria-hidden": "true" })
              ] }),
              /* @__PURE__ */ jsxs9("div", { className: "bb-drawer-caption", title: activeProject, children: [
                /* @__PURE__ */ jsx9(FolderOpen, { size: 12, "aria-hidden": "true" }),
                /* @__PURE__ */ jsx9("span", { children: campaignName || activeProject || "Bench workspace" })
              ] })
            ] }),
            /* @__PURE__ */ jsxs9("div", { className: "bb-drawer-actions", children: [
              /* @__PURE__ */ jsx9(
                "button",
                {
                  type: "button",
                  className: "bb-hw-icon",
                  "aria-label": "Research notebook",
                  title: notebookOpen ? "Return to assistant" : "Open research notebook",
                  "aria-pressed": notebookOpen,
                  "aria-controls": "bb-research-notebook",
                  onClick: onToggleNotebook,
                  children: /* @__PURE__ */ jsx9(BookOpen, { size: 16, "aria-hidden": "true" })
                }
              ),
              /* @__PURE__ */ jsx9("button", { type: "button", className: "bb-hw-icon", "aria-label": themeAction, title: themeAction, onClick: onToggleTheme, children: theme === "night" ? /* @__PURE__ */ jsx9(Sun, { size: 16 }) : /* @__PURE__ */ jsx9(Moon, { size: 16 }) }),
              /* @__PURE__ */ jsx9("button", { type: "button", className: "bb-hw-icon", "aria-label": "Collapse assistant panel", title: "Collapse assistant panel", onClick: onClose, children: /* @__PURE__ */ jsx9(PanelRightClose, { size: 18 }) })
            ] })
          ] }),
          harknessEnabled && /* @__PURE__ */ jsx9(HarknessDrawer, { open: open && provider === "harkness", obscured: notebookOpen, provider: "harkness", activeProject, theme, draftRequest }),
          harknessEnabled && /* @__PURE__ */ jsx9(HarknessDrawer, { open: open && provider === "harkness-antigravity", obscured: notebookOpen, provider: "harkness-antigravity", activeProject, theme }),
          /* @__PURE__ */ jsx9(HarknessDrawer, { open: open && provider === "antigravity", obscured: notebookOpen, provider: "antigravity", activeProject, theme }),
          open && provider === "conductor" && /* @__PURE__ */ jsx9(ConductorWorkbench, { activeProject, obscured: notebookOpen }, activeProject),
          /* @__PURE__ */ jsx9(NotebookWorkbench, { visible: open && notebookOpen, activeProject })
        ]
      }
    )
  ] });
}

// src/views/BenchmarksTab.tsx
import { useAppApi as useAppApi6 } from "@kirocrew/app-sdk";
import { Badge as Badge2, Btn as Btn3, Card, CardTitle, EmptyState } from "@kirocrew/app-sdk/ui";
import { useEffect as useEffect7, useRef as useRef7, useState as useState10 } from "react";
import { Fragment as Fragment9, jsx as jsx10, jsxs as jsxs10 } from "react/jsx-runtime";
var RECEIPT_TRACKS = [
  { key: "all", label: "All tracks" },
  { key: "agent_track", label: "Agent" },
  { key: "weight_track", label: "Weight" }
];
var BENCHMARK_VIEWS = [
  { key: "matrix", label: "Scorecards" },
  { key: "runner", label: "Suite runner" },
  { key: "traces", label: "Traces" }
];
function Verdict({ receipt }) {
  const outcome = receipt.verdict ?? receipt.mcnemar_verdict ?? receipt.mcnemar_gate;
  return /* @__PURE__ */ jsx10(Badge2, { variant: outcome === "PASS" ? "ok" : "muted", children: receiptVerdict(outcome) });
}
function Provenance({ receipt }) {
  return /* @__PURE__ */ jsxs10("details", { children: [
    /* @__PURE__ */ jsx10("summary", { children: "Provenance" }),
    /* @__PURE__ */ jsxs10("div", { className: "bb-mono bb-path", children: [
      "Commit ",
      String(receipt.git_sha ?? "unknown"),
      /* @__PURE__ */ jsx10("br", {}),
      "Review ",
      String(receipt.occamy_verdict ?? "unknown")
    ] }),
    typeof receipt.candidate_id === "string" && /* @__PURE__ */ jsx10("p", { className: "bb-mono bb-path", children: receipt.candidate_id }),
    typeof receipt.reason === "string" && /* @__PURE__ */ jsx10("p", { children: receipt.reason })
  ] });
}
function samples(receipt) {
  return String(receipt.n_samples ?? receipt.n ?? receipt.sample_size ?? "Unknown");
}
function BenchmarksTab({ activeProject, campaignName, workerOnline }) {
  const api = useAppApi6();
  const apiRef = useRef7(api);
  apiRef.current = api;
  const [track, setTrack] = useState10("all");
  const [allCampaigns, setAllCampaigns] = useState10(false);
  const [offset, setOffset] = useState10(0);
  const [ledger, setLedger] = useState10(null);
  const [ledgerError, setLedgerError] = useState10(null);
  const [revision, setRevision] = useState10(0);
  const [sub, setSub] = useState10("matrix");
  const [comparison, setComparison] = useState10(null);
  const [suites, setSuites] = useState10([]);
  const [traces, setTraces] = useState10([]);
  const [pelican, setPelican] = useState10(null);
  const [model, setModel] = useState10(null);
  const [suite, setSuite] = useState10("gsm8k");
  const [limit, setLimit] = useState10(10);
  const [liveEval, setLiveEval] = useState10(false);
  const [running, setRunning] = useState10(false);
  const [runResult, setRunResult] = useState10(null);
  const [error, setError] = useState10(null);
  const [loadError, setLoadError] = useState10(null);
  const [loading, setLoading] = useState10(true);
  useEffect7(() => {
    let current = true;
    setLoading(true);
    const client = apiRef.current;
    const scope = `project=${encodeURIComponent(activeProject)}`;
    void Promise.allSettled([
      client.get(`${API}/benchmarks/comparison?${scope}`),
      client.get(`${API}/benchmarks/15`),
      client.get(`${API}/benchmarks/traces?${scope}&limit=30`),
      client.get(`${API}/pelican`),
      client.get(`${API}/models?${scope}`)
    ]).then(([scores, catalog, traceResult, showcase, inventory]) => {
      if (!current) return;
      setComparison(scores.status === "fulfilled" ? scores.value : null);
      setSuites(catalog.status === "fulfilled" ? catalog.value.suites : []);
      setTraces(traceResult.status === "fulfilled" ? traceResult.value.traces : []);
      setPelican(showcase.status === "fulfilled" ? showcase.value : null);
      setModel(inventory.status === "fulfilled" ? inventory.value.models.find((row) => row.weights_status === "weights_ready") ?? null : null);
      const failed = [scores, catalog, traceResult, inventory].some((result) => result.status === "rejected");
      setLoadError(failed ? "Some campaign benchmark data could not be loaded." : null);
      setLoading(false);
    });
    return () => {
      current = false;
    };
  }, [activeProject, revision]);
  useEffect7(() => {
    let current = true;
    const query = new URLSearchParams({ limit: "20", offset: String(offset), order: "latest" });
    if (!allCampaigns) query.set("project", activeProject);
    if (track !== "all") query.set("track", track);
    setLedger(null);
    setLedgerError(null);
    void apiRef.current.get(`${API}/fusion/receipts?${query}`).then(
      (data) => {
        if (current) setLedger(data);
      },
      (err) => {
        if (current) setLedgerError(err instanceof Error ? err.message : String(err));
      }
    );
    return () => {
      current = false;
    };
  }, [track, offset, revision, activeProject, allCampaigns]);
  async function runFlight() {
    setRunning(true);
    setError(null);
    setRunResult(null);
    try {
      const res = await api.post(`${API}/benchmarks/run`, { project_id: activeProject, suite, limit, live: liveEval });
      setRunResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setRunning(false);
    }
  }
  const rows = comparison?.rows ?? [];
  const pelicanModels = pelican?.models ?? [];
  return /* @__PURE__ */ jsxs10("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs10("div", { className: "bb-between", children: [
      /* @__PURE__ */ jsx10("nav", { className: "bb-section-nav", "aria-label": "Benchmark views", children: BENCHMARK_VIEWS.map(({ key, label: label2 }) => /* @__PURE__ */ jsx10("button", { type: "button", "aria-current": sub === key ? "page" : void 0, onClick: () => setSub(key), children: label2 }, key)) }),
      /* @__PURE__ */ jsx10(Btn3, { onClick: () => setRevision((value) => value + 1), children: "Refresh benchmarks" })
    ] }),
    loadError && /* @__PURE__ */ jsx10("p", { className: "bb-muted", role: "status", children: loadError }),
    sub === "matrix" && /* @__PURE__ */ jsxs10(Card, { children: [
      /* @__PURE__ */ jsx10(CardTitle, { children: "Campaign scorecards" }),
      comparison?.source && /* @__PURE__ */ jsxs10("p", { className: "bb-muted", children: [
        "Source ",
        comparison.source,
        comparison.n_per_suite ? ` \xB7 ${comparison.n_per_suite} samples per suite` : ""
      ] }),
      loading && !comparison ? /* @__PURE__ */ jsx10("p", { role: "status", children: "Loading campaign scores\u2026" }) : !comparison ? /* @__PURE__ */ jsx10(EmptyState, { title: "Campaign scores unavailable" }) : rows.length === 0 ? /* @__PURE__ */ jsx10(EmptyState, { title: "No comparison scores recorded for this campaign" }) : /* @__PURE__ */ jsxs10(Fragment9, { children: [
        /* @__PURE__ */ jsx10("div", { className: "bb-table-wrap bb-campaign-receipt-table", children: /* @__PURE__ */ jsxs10("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx10("thead", { children: /* @__PURE__ */ jsxs10("tr", { children: [
            /* @__PURE__ */ jsx10("th", { children: "Suite" }),
            /* @__PURE__ */ jsx10("th", { children: "Base" }),
            /* @__PURE__ */ jsx10("th", { children: "Candidate" }),
            /* @__PURE__ */ jsx10("th", { children: "Samples" }),
            /* @__PURE__ */ jsx10("th", { children: "Change" })
          ] }) }),
          /* @__PURE__ */ jsx10("tbody", { children: rows.map((row) => /* @__PURE__ */ jsxs10("tr", { children: [
            /* @__PURE__ */ jsxs10("td", { children: [
              row.suite,
              row.grade_note && /* @__PURE__ */ jsx10("div", { className: "bb-muted", children: row.grade_note })
            ] }),
            /* @__PURE__ */ jsx10("td", { children: campaignScore(row.base) }),
            /* @__PURE__ */ jsx10("td", { children: campaignScore(row.champion) }),
            /* @__PURE__ */ jsx10("td", { children: row.samples ?? comparison?.n_per_suite ?? "\u2014" }),
            /* @__PURE__ */ jsx10("td", { children: typeof row.delta === "number" ? `${row.delta > 0 ? "+" : ""}${row.delta.toFixed(1)} pp` : "\u2014" })
          ] }, row.suite)) })
        ] }) }),
        /* @__PURE__ */ jsx10("ul", { className: "bb-campaign-receipt-list", children: rows.map((row) => /* @__PURE__ */ jsxs10("li", { children: [
          /* @__PURE__ */ jsx10("strong", { children: row.suite }),
          row.grade_note ? /* @__PURE__ */ jsx10("span", { className: "bb-muted", children: row.grade_note }) : /* @__PURE__ */ jsxs10("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs10("span", { children: [
              "Base ",
              campaignScore(row.base)
            ] }),
            /* @__PURE__ */ jsxs10("span", { children: [
              "Candidate ",
              campaignScore(row.champion)
            ] })
          ] }),
          /* @__PURE__ */ jsxs10("span", { className: "bb-muted", children: [
            row.samples ?? comparison?.n_per_suite ?? "Unknown",
            " samples"
          ] })
        ] }, row.suite)) })
      ] })
    ] }),
    sub === "runner" && /* @__PURE__ */ jsxs10("div", { className: "bb-split", children: [
      /* @__PURE__ */ jsxs10(Card, { children: [
        /* @__PURE__ */ jsx10(CardTitle, { children: "Run a benchmark" }),
        /* @__PURE__ */ jsxs10("p", { className: "bb-muted", children: [
          campaignName ?? activeProject,
          model?.id ? ` \xB7 ${model.id}` : ""
        ] }),
        /* @__PURE__ */ jsxs10("div", { className: "bb-stack", children: [
          /* @__PURE__ */ jsxs10("label", { className: "bb-stack", children: [
            "Benchmark suite",
            /* @__PURE__ */ jsx10("select", { className: "bb-select", value: suite, onChange: (event) => setSuite(event.target.value), children: suites.map((row) => /* @__PURE__ */ jsx10("option", { value: row.id, children: row.name }, row.id)) })
          ] }),
          /* @__PURE__ */ jsxs10("label", { className: "bb-stack", children: [
            "Sample limit",
            /* @__PURE__ */ jsx10("input", { className: "bb-input", type: "number", min: 1, max: 200, value: limit, onChange: (event) => setLimit(Number(event.target.value) || 10) })
          ] }),
          /* @__PURE__ */ jsxs10("label", { className: "bb-row", children: [
            /* @__PURE__ */ jsx10("input", { type: "checkbox", checked: liveEval, disabled: !workerOnline || !model, onChange: (event) => setLiveEval(event.target.checked) }),
            "Run live",
            !model ? " \xB7 no compatible checkpoint" : !workerOnline ? " \xB7 worker offline" : ""
          ] }),
          /* @__PURE__ */ jsx10(Btn3, { primary: true, disabled: running || !workerOnline || !suites.length || !Number.isInteger(limit) || limit < 1 || limit > 200 || liveEval && !model, onClick: () => void runFlight(), children: running ? "Evaluating\u2026" : liveEval ? "Run live benchmark" : "Read cached benchmark" }),
          error && /* @__PURE__ */ jsx10("p", { role: "alert", children: error }),
          runResult && /* @__PURE__ */ jsx10("p", { role: "status", children: runResult.status === "ok" ? `${fmtPct(runResult.accuracy)} (${runResult.passed_samples}/${runResult.evaluated_samples}) \xB7 ${runResult.source ?? "source unavailable"}` : runResult.message || runResult.error || runResult.status })
        ] })
      ] }),
      /* @__PURE__ */ jsxs10(Card, { children: [
        /* @__PURE__ */ jsx10(CardTitle, { children: "Shared suite catalog" }),
        /* @__PURE__ */ jsx10("ul", { className: "bb-stack", style: { paddingInlineStart: 18 }, children: suites.map((row) => /* @__PURE__ */ jsx10("li", { children: /* @__PURE__ */ jsx10("button", { type: "button", className: `bb-chip${suite === row.id ? " active" : ""}`, "aria-pressed": suite === row.id, onClick: () => setSuite(row.id), children: row.name }) }, row.id)) })
      ] })
    ] }),
    sub === "traces" && /* @__PURE__ */ jsxs10("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs10(Card, { children: [
        /* @__PURE__ */ jsx10(CardTitle, { children: "Campaign traces" }),
        loading && !traces.length ? /* @__PURE__ */ jsx10("p", { role: "status", children: "Loading campaign traces\u2026" }) : !traces.length ? /* @__PURE__ */ jsx10(EmptyState, { title: "No sample traces recorded for this campaign" }) : /* @__PURE__ */ jsx10("div", { className: "bb-stack", children: traces.slice(0, 25).map((trace, index) => {
          const passed = trace.passed ?? trace.is_correct ?? trace.is_passed;
          const expected = trace.expected ?? trace.reference_answer ?? trace.target;
          return /* @__PURE__ */ jsxs10("details", { children: [
            /* @__PURE__ */ jsxs10("summary", { children: [
              trace.suite || "Unknown suite",
              " \xB7 ",
              typeof passed === "boolean" ? passed ? "Passed" : "Failed" : "Outcome unrecorded"
            ] }),
            /* @__PURE__ */ jsx10("p", { className: "bb-path", children: String(trace.prompt || "").slice(0, 240) }),
            expected != null && /* @__PURE__ */ jsxs10("p", { className: "bb-path", children: [
              "Expected ",
              String(expected).slice(0, 160)
            ] })
          ] }, index);
        }) })
      ] }),
      /* @__PURE__ */ jsxs10(Card, { children: [
        /* @__PURE__ */ jsx10(CardTitle, { children: "Shared Pelican showcase" }),
        !pelicanModels.length ? /* @__PURE__ */ jsx10(EmptyState, { title: "No showcase reports recorded" }) : /* @__PURE__ */ jsx10("div", { className: "bb-stack", children: pelicanModels.map((row, index) => /* @__PURE__ */ jsxs10("div", { className: "bb-path", children: [
          /* @__PURE__ */ jsx10("strong", { children: row.model || row.model_name || `Model ${index + 1}` }),
          /* @__PURE__ */ jsxs10("div", { className: "bb-muted", children: [
            "Structural ",
            row.structural_score ?? "\u2014",
            " \xB7 Perceptual ",
            row.perceptual_score ?? "\u2014",
            " \xB7 Rigor ",
            row.visual_rigor_score ?? "\u2014"
          ] })
        ] }, index)) })
      ] })
    ] }),
    /* @__PURE__ */ jsxs10(Card, { children: [
      /* @__PURE__ */ jsxs10("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsx10(CardTitle, { children: allCampaigns ? "Shared evaluation receipts" : "Campaign and related model receipts" }),
        /* @__PURE__ */ jsxs10("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx10(
            "button",
            {
              type: "button",
              className: `bb-chip${allCampaigns ? " active" : ""}`,
              "aria-pressed": allCampaigns,
              onClick: () => {
                setAllCampaigns((value) => !value);
                setOffset(0);
              },
              children: "All campaigns"
            }
          ),
          /* @__PURE__ */ jsx10("div", { className: "bb-section-nav", role: "group", "aria-label": "Receipt track", children: RECEIPT_TRACKS.map(({ key, label: label2 }) => /* @__PURE__ */ jsx10("button", { type: "button", "aria-pressed": track === key, onClick: () => {
            setTrack(key);
            setOffset(0);
          }, children: label2 }, key)) })
        ] })
      ] }),
      ledgerError ? /* @__PURE__ */ jsxs10("p", { className: "bb-muted", role: "status", children: [
        "Could not load receipts. ",
        ledgerError
      ] }) : !ledger ? /* @__PURE__ */ jsx10("p", { className: "bb-muted", role: "status", children: "Loading receipts\u2026" }) : ledger.status !== "available" ? /* @__PURE__ */ jsx10("p", { className: "bb-muted", children: "Receipt ledger unavailable." }) : ledger.receipts.length === 0 ? /* @__PURE__ */ jsx10(EmptyState, { title: "No receipts match these filters" }) : /* @__PURE__ */ jsxs10(Fragment9, { children: [
        /* @__PURE__ */ jsx10("div", { className: "bb-table-wrap bb-campaign-receipt-table", children: /* @__PURE__ */ jsxs10("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx10("thead", { children: /* @__PURE__ */ jsxs10("tr", { children: [
            /* @__PURE__ */ jsx10("th", { children: "Evaluation" }),
            /* @__PURE__ */ jsx10("th", { children: "Track" }),
            /* @__PURE__ */ jsx10("th", { children: "Outcome" }),
            /* @__PURE__ */ jsx10("th", { children: "Samples" }),
            /* @__PURE__ */ jsx10("th", { children: "Evidence" })
          ] }) }),
          /* @__PURE__ */ jsx10("tbody", { children: ledger.receipts.map((receipt, index) => /* @__PURE__ */ jsxs10("tr", { children: [
            /* @__PURE__ */ jsxs10("td", { children: [
              receiptTitle(receipt, `Receipt ${offset + index + 1}`),
              receipt.campaign_match === "model" && /* @__PURE__ */ jsx10("div", { className: "bb-muted", children: "Related model" })
            ] }),
            /* @__PURE__ */ jsx10("td", { children: receiptTrack(receipt.track) }),
            /* @__PURE__ */ jsx10("td", { children: /* @__PURE__ */ jsx10(Verdict, { receipt }) }),
            /* @__PURE__ */ jsx10("td", { children: samples(receipt) }),
            /* @__PURE__ */ jsx10("td", { children: /* @__PURE__ */ jsx10(Provenance, { receipt }) })
          ] }, String(receipt.receipt_id ?? offset + index))) })
        ] }) }),
        /* @__PURE__ */ jsx10("ul", { className: "bb-campaign-receipt-list", children: ledger.receipts.map((receipt, index) => /* @__PURE__ */ jsxs10("li", { children: [
          /* @__PURE__ */ jsx10("strong", { children: receiptTitle(receipt, `Receipt ${offset + index + 1}`) }),
          /* @__PURE__ */ jsxs10("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsx10(Verdict, { receipt }),
            /* @__PURE__ */ jsxs10("span", { children: [
              samples(receipt),
              " samples"
            ] })
          ] }),
          /* @__PURE__ */ jsxs10("div", { className: "bb-muted", children: [
            receiptTrack(receipt.track),
            receipt.campaign_match === "model" ? " \xB7 Related model" : ""
          ] }),
          /* @__PURE__ */ jsx10(Provenance, { receipt })
        ] }, String(receipt.receipt_id ?? offset + index))) })
      ] }),
      ledger?.status === "available" && ledger.total > 0 && /* @__PURE__ */ jsxs10("div", { className: "bb-between bb-pagination", children: [
        /* @__PURE__ */ jsxs10("span", { className: "bb-muted", children: [
          offset + 1,
          "\u2013",
          Math.min(offset + ledger.receipts.length, ledger.total),
          " of ",
          Math.min(ledger.total, 1e3),
          ledger.total > 1e3 ? " most recent" : ""
        ] }),
        /* @__PURE__ */ jsxs10("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx10(Btn3, { disabled: offset === 0, onClick: () => setOffset(Math.max(0, offset - 20)), children: "Previous" }),
          /* @__PURE__ */ jsx10(Btn3, { disabled: offset + 20 >= Math.min(ledger.total, 1e3), onClick: () => setOffset(offset + 20), children: "Next" })
        ] })
      ] })
    ] })
  ] });
}

// src/views/LibraryTab.tsx
import { useAppApi as useAppApi7 } from "@kirocrew/app-sdk";
import { Badge as Badge3, Btn as Btn4, Card as Card2, CardTitle as CardTitle2, EmptyState as EmptyState2 } from "@kirocrew/app-sdk/ui";
import { useCallback, useEffect as useEffect8, useMemo as useMemo3, useRef as useRef8, useState as useState11 } from "react";
import { jsx as jsx11, jsxs as jsxs11 } from "react/jsx-runtime";
var SOURCE_LABELS = {
  all: "All",
  platform_atlas: "Platform Atlas",
  harkness_notebook: "Harness Notebooks",
  research_notes: "Research Notes",
  briefs: "Auto-Briefs",
  scorecards: "Scorecards",
  campaign_files: "Campaign files",
  papers: "Papers"
};
function LibraryTab({ activeProject }) {
  const api = useAppApi7();
  const apiRef = useRef8(api);
  apiRef.current = api;
  const requestId = useRef8(0);
  const listRequestId = useRef8(0);
  const [scope, setScope] = useState11(activeProject ? "campaign" : "shared");
  const [source, setSource] = useState11("all");
  const [query, setQuery] = useState11("");
  const [items, setItems] = useState11([]);
  const [selected, setSelected] = useState11(null);
  const [publicSafePreview, setPublicSafePreview] = useState11(false);
  const [content, setContent] = useState11(null);
  const [truncated, setTruncated] = useState11(false);
  const [readError, setReadError] = useState11("");
  const [readNote, setReadNote] = useState11("");
  const [loading, setLoading] = useState11(false);
  const [listing, setListing] = useState11(true);
  const [error, setError] = useState11(null);
  const [pipelineBusy, setPipelineBusy] = useState11("");
  const [pipelineNotice, setPipelineNotice] = useState11(null);
  const load = useCallback(async () => {
    const id = ++listRequestId.current;
    setListing(true);
    if (scope === "campaign" && activeProject) {
      try {
        const res = await apiRef.current.get(`${API}/library?project=${encodeURIComponent(activeProject)}`);
        if (id !== listRequestId.current) return;
        setItems(res.items.map((item) => ({
          ...item,
          source: /scorecard|paired_behavior/i.test(String(item.rel_path)) ? "scorecards" : "campaign_files",
          visibility: "Internal Only",
          legacy: true
        })));
        setError(null);
      } catch (err) {
        if (id === listRequestId.current) setError(err instanceof Error ? err.message : "Campaign library unavailable");
      } finally {
        if (id === listRequestId.current) setListing(false);
      }
      return;
    }
    const [vault, legacy] = await Promise.allSettled([
      apiRef.current.get(`${API}/fusion/vault`),
      apiRef.current.get(`${API}/library`)
    ]);
    if (id !== listRequestId.current) return;
    setListing(false);
    const documents = vault.status === "fulfilled" ? vault.value.items ?? [] : [];
    const scorecards = legacy.status === "fulfilled" ? (legacy.value.items ?? []).filter((item) => /scorecard/i.test(String(item.rel_path)) && item.kind !== "output").map((item) => ({
      ...item,
      id: item.id || `legacy:${item.rel_path}`,
      source: "scorecards",
      visibility: "Internal Only",
      legacy: true
    })) : [];
    setItems([...documents, ...scorecards]);
    setError(
      [
        vault.status === "rejected" ? "Federated vault unavailable" : "",
        legacy.status === "rejected" ? "Scorecards unavailable" : ""
      ].filter(Boolean).join(" \xB7 ") || null
    );
  }, [scope, activeProject]);
  useEffect8(() => {
    void load();
    return () => {
      listRequestId.current++;
      requestId.current++;
    };
  }, [load]);
  function changeScope(next) {
    if (next === scope) return;
    setScope(next);
    setSource("all");
    setSelected(null);
    setContent(null);
    setItems([]);
    setError(null);
    setPipelineNotice(null);
  }
  const availableSources = useMemo3(() => {
    const keys = /* @__PURE__ */ new Set(["all"]);
    for (const it of items) keys.add(it.source);
    return Array.from(keys).map((k) => [k, SOURCE_LABELS[k] ?? k]);
  }, [items]);
  const filtered = useMemo3(
    () => items.filter(
      (item) => (source === "all" || item.source === source) && `${item.title} ${item.rel_path} ${item.source}`.toLowerCase().includes(query.trim().toLowerCase())
    ),
    [items, source, query]
  );
  async function inspect(item, redacted = publicSafePreview) {
    const id = ++requestId.current;
    setSelected(item);
    setLoading(true);
    setContent(null);
    setReadError("");
    setReadNote("");
    setPipelineNotice(null);
    try {
      const params = item.legacy ? new URLSearchParams({ path: item.rel_path }) : new URLSearchParams({ source: item.source, rel_path: item.rel_path });
      if (item.legacy && scope === "campaign" && activeProject) params.set("project", activeProject);
      if (redacted) params.set("redacted", "1");
      const route3 = item.legacy ? "reports/content" : "fusion/doc";
      const result = await api.get(`${API}/${route3}?${params}`);
      if (redacted && (result.redacted !== true || result.redacted_preview !== true)) throw new Error("Public-safe preview unavailable.");
      if (id !== requestId.current) return;
      setTruncated(result.truncated === true);
      if (typeof result.content === "string") setContent(result.content);
      else if (result.content === null) setReadNote(result.note || "This binary file has no text preview.");
      else throw new Error("The server returned no document content.");
    } catch (err) {
      if (id === requestId.current) setReadError(err instanceof Error ? err.message : String(err));
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }
  function togglePreview() {
    const redacted = !publicSafePreview;
    setPublicSafePreview(redacted);
    if (selected) void inspect(selected, redacted);
  }
  async function stageExport(target) {
    if (!selected || pipelineBusy) return;
    const request = requestId.current;
    setPipelineBusy(`export-${target}`);
    setPipelineNotice(null);
    try {
      const res = await api.post(`${API}/fusion/pipeline/export`, {
        target,
        experiment_id: activeProject,
        rel_path: selected.rel_path,
        source: selected.legacy ? void 0 : selected.source,
        project: scope === "campaign" ? activeProject : void 0
      });
      if (res.ok !== true || !res.staged_path) throw new Error(res.error || res.message || "The server did not confirm a staged draft.");
      if (request === requestId.current) setPipelineNotice({ error: false, message: `Draft staged locally \xB7 ${res.staged_path}` });
    } catch (err) {
      if (request === requestId.current) setPipelineNotice({ error: true, message: err instanceof Error ? err.message : String(err) });
    } finally {
      setPipelineBusy("");
    }
  }
  return /* @__PURE__ */ jsxs11("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs11("div", { className: "bb-section-nav", role: "group", "aria-label": "Library scope", children: [
      /* @__PURE__ */ jsx11("button", { type: "button", "aria-pressed": scope === "campaign", disabled: !activeProject, onClick: () => changeScope("campaign"), children: "Campaign library" }),
      /* @__PURE__ */ jsx11("button", { type: "button", "aria-pressed": scope === "shared", onClick: () => changeScope("shared"), children: "Shared library" })
    ] }),
    /* @__PURE__ */ jsxs11("div", { className: "bb-between", children: [
      /* @__PURE__ */ jsx11("div", { className: "bb-chip-rail", children: availableSources.map(([key, label2]) => /* @__PURE__ */ jsx11(
        "button",
        {
          type: "button",
          className: `bb-chip ${source === key ? "active" : ""}`,
          "aria-pressed": source === key,
          onClick: () => setSource(key),
          children: label2
        },
        key
      )) }),
      /* @__PURE__ */ jsxs11("div", { className: "bb-row", children: [
        /* @__PURE__ */ jsx11(
          "input",
          {
            className: "bb-input",
            "aria-label": "Search library",
            placeholder: scope === "campaign" ? "Search campaign files\u2026" : "Search shared sources\u2026",
            value: query,
            onChange: (e) => setQuery(e.target.value)
          }
        ),
        /* @__PURE__ */ jsxs11(Btn4, { disabled: listing, onClick: () => void load(), children: [
          /* @__PURE__ */ jsx11(RefreshCw, { size: 15, "aria-hidden": "true" }),
          "Refresh list"
        ] })
      ] })
    ] }),
    error && /* @__PURE__ */ jsxs11(Card2, { children: [
      /* @__PURE__ */ jsx11(Badge3, { variant: "warn", children: "unavailable" }),
      " ",
      error
    ] }),
    /* @__PURE__ */ jsxs11("div", { className: "bb-split", children: [
      /* @__PURE__ */ jsx11("div", { className: selected ? "bb-hide-mobile" : "", children: /* @__PURE__ */ jsxs11(Card2, { children: [
        /* @__PURE__ */ jsxs11(CardTitle2, { children: [
          "Documents (",
          filtered.length,
          ")"
        ] }),
        /* @__PURE__ */ jsx11("div", { className: "bb-document-list", children: filtered.map((item) => /* @__PURE__ */ jsxs11(
          "button",
          {
            type: "button",
            className: `bb-list-item bb-library-item ${selected?.id === item.id ? "active" : ""}`,
            onClick: () => void inspect(item),
            children: [
              /* @__PURE__ */ jsxs11("div", { style: { minWidth: 0 }, children: [
                /* @__PURE__ */ jsxs11("div", { className: "bb-file-meta bb-muted", children: [
                  /^jsonl?$/i.test(item.type) ? /* @__PURE__ */ jsx11(Braces, { size: 14, "aria-hidden": "true" }) : /* @__PURE__ */ jsx11(FileText, { size: 14, "aria-hidden": "true" }),
                  " ",
                  SOURCE_LABELS[item.source] ?? item.source,
                  " \xB7 ",
                  item.type
                ] }),
                /* @__PURE__ */ jsx11("strong", { style: { overflowWrap: "anywhere" }, children: item.title })
              ] }),
              /* @__PURE__ */ jsxs11("div", { className: "bb-row", children: [
                /* @__PURE__ */ jsx11(Badge3, { variant: item.visibility === "Public-Safe" ? "ok" : "warn", children: item.visibility }),
                /* @__PURE__ */ jsx11(Badge3, { variant: "muted", children: fmtBytes(item.size_bytes) })
              ] })
            ]
          },
          item.id
        )) }),
        filtered.length === 0 && (listing ? /* @__PURE__ */ jsx11("p", { role: "status", children: "Loading library\u2026" }) : !error && /* @__PURE__ */ jsx11(EmptyState2, { title: scope === "campaign" ? "No matching campaign files" : "No matching shared documents" }))
      ] }) }),
      /* @__PURE__ */ jsxs11(Card2, { children: [
        /* @__PURE__ */ jsxs11("div", { className: "bb-between", style: { marginBottom: 8 }, children: [
          /* @__PURE__ */ jsxs11("div", { className: "bb-row", children: [
            selected && /* @__PURE__ */ jsx11("span", { className: "bb-mobile-only", children: /* @__PURE__ */ jsxs11(Btn4, { onClick: () => setSelected(null), children: [
              /* @__PURE__ */ jsx11(ArrowLeft, { size: 15, "aria-hidden": "true" }),
              " Documents (",
              filtered.length,
              ")"
            ] }) }),
            /* @__PURE__ */ jsx11(CardTitle2, { children: selected?.title ?? "Document Reader" })
          ] }),
          /* @__PURE__ */ jsxs11(
            "button",
            {
              type: "button",
              className: `bb-chip ${publicSafePreview ? "active" : ""}`,
              "aria-pressed": publicSafePreview,
              disabled: !selected,
              onClick: togglePreview,
              children: [
                /* @__PURE__ */ jsx11(ShieldCheck, { size: 15, "aria-hidden": "true" }),
                " Redact preview"
              ]
            }
          )
        ] }),
        selected && /* @__PURE__ */ jsx11("div", { className: "bb-mono bb-muted", style: { marginBottom: 8, overflowWrap: "anywhere" }, children: selected.rel_path }),
        !selected ? /* @__PURE__ */ jsxs11("div", { className: "bb-library-empty", children: [
          /* @__PURE__ */ jsx11(BookOpen, { size: 26, "aria-hidden": "true" }),
          /* @__PURE__ */ jsx11(EmptyState2, { title: "Select a document", subtitle: "Choose a file to read its contents." })
        ] }) : loading ? /* @__PURE__ */ jsx11("p", { className: "bb-muted", role: "status", children: "Loading document\u2026" }) : readError ? /* @__PURE__ */ jsxs11("div", { className: "bb-feedback", role: "alert", children: [
          readError,
          " ",
          /* @__PURE__ */ jsx11(Btn4, { onClick: () => void inspect(selected), children: "Retry preview" })
        ] }) : readNote ? /* @__PURE__ */ jsx11("p", { role: "status", children: readNote }) : /* @__PURE__ */ jsx11(
          MarkdownReader,
          {
            content: content ?? "",
            relPath: selected.rel_path,
            publicSafe: publicSafePreview,
            truncated,
            onStageExport: (t) => void stageExport(t),
            pipelineBusy
          },
          selected.id
        ),
        pipelineNotice && /* @__PURE__ */ jsx11("p", { className: "bb-feedback", role: pipelineNotice.error ? "alert" : "status", children: pipelineNotice.message })
      ] })
    ] })
  ] });
}

// src/views/OverviewTab.tsx
import { Badge as Badge4, Btn as Btn5, Card as Card3, CardTitle as CardTitle3, EmptyState as EmptyState3, StatCard } from "@kirocrew/app-sdk/ui";
import { useEffect as useEffect9, useRef as useRef9, useState as useState12 } from "react";
import { useAppApi as useAppApi8 } from "@kirocrew/app-sdk";
import { jsx as jsx12, jsxs as jsxs12 } from "react/jsx-runtime";
function OverviewTab({ data, fusion, busy, refreshKey, lastSynced, workerStopBlocked, onWorkerAction, onSwarmAction, onOpenBenchmarks }) {
  const api = useAppApi8();
  const apiRef = useRef9(api);
  apiRef.current = api;
  const [adapters, setAdapters] = useState12(null);
  const [receipts, setReceipts] = useState12();
  useEffect9(() => {
    let cancelled = false;
    const api2 = apiRef.current;
    void Promise.allSettled([
      api2.get(`${API}/fusion/adapters?project=${encodeURIComponent(data.active_project)}`),
      api2.get(`${API}/fusion/receipts?order=latest&limit=3&project=${encodeURIComponent(data.active_project)}`)
    ]).then(([adapterResult, receiptResult]) => {
      if (cancelled) return;
      setAdapters(adapterResult.status === "fulfilled" ? adapterResult.value : null);
      setReceipts(receiptResult.status === "fulfilled" ? receiptResult.value : null);
    });
    return () => {
      cancelled = true;
    };
  }, [refreshKey, data.active_project]);
  const [showQuarantine, setShowQuarantine] = useState12(false);
  const [showAllRuns, setShowAllRuns] = useState12(false);
  const [pipeBusy, setPipeBusy] = useState12("");
  const [pipeResult, setPipeResult] = useState12(null);
  const [exportTarget, setExportTarget] = useState12("hf");
  const pipelineRequest = useRef9(null);
  useEffect9(() => () => pipelineRequest.current?.abort(), []);
  async function runPipeline(action, path, payload = {}) {
    if (pipelineRequest.current) return;
    const request = new AbortController();
    pipelineRequest.current = request;
    setPipeBusy(action);
    setPipeResult(null);
    try {
      const res = await apiRef.current.post(`${API}${path}`, {
        experiment_id: data.active_project,
        project: data.active_project,
        ...action === "sync" || action === "briefs" ? { background: true } : {},
        ...payload
      });
      const result = await awaitPipelineJob(apiRef.current, res, request.signal);
      setPipeResult({ message: result.message || "The server confirmed completion.", result });
    } catch (err) {
      if (!request.signal.aborted) setPipeResult({ message: err instanceof Error ? err.message : String(err), error: true });
    } finally {
      pipelineRequest.current = null;
      if (!request.signal.aborted) setPipeBusy("");
    }
  }
  const swarm = data.live_swarm;
  const workerOnline = data.worker.state === "online";
  const project = data.project;
  const pauseLaunch = Boolean(project?.lifecycle_status && project.lifecycle_status !== "active");
  const workerStarting = data.worker.state === "starting";
  const swarmRunningElsewhere = data.worker.swarm_running === true && !swarm.is_running;
  const workerTracked = data.worker.managed === true;
  const canRequestStop = workerOnline || workerTracked;
  const swarmStopping = swarm.status === "STOPPING";
  const swarmManagedElsewhere = swarm.is_running && swarm.managed === false;
  const workerReason = workerStarting ? "Worker startup is in progress." : workerOnline && data.worker.managed === false ? "This worker is managed outside Research Bench. Stop it in its launcher." : workerStopBlocked ? "A shared job or resource lease is using this worker." : !workerOnline && workerTracked ? "The tracked worker is unresponsive. You can stop its process." : !workerOnline && !data.worker.mlx_python_exists ? "Configure the MLX Python interpreter to start the worker." : "";
  const launchReason = pauseLaunch ? "Restore active status in Manage to launch a new swarm." : swarmRunningElsewhere ? "Another campaign is using the worker." : !workerOnline ? "Start the shared MLX worker to launch a swarm." : "";
  const swarmLabel = swarmStopping ? "Swarm stopping" : swarm.is_running ? "Swarm running" : swarm.status === "COMPLETED" ? "Swarm completed" : swarm.status === "STOPPED" ? "Swarm stopped" : swarm.status === "FAILED" ? "Swarm failed" : swarm.status === "STARTING" ? "Swarm starting" : "Swarm status unknown";
  const genVal = swarm.current_generation != null && swarm.total_generations != null ? `${swarm.current_generation} / ${swarm.total_generations}` : `${data.generations.length} logged`;
  const tokVal = swarm.tokens_processed != null ? `${Number(swarm.tokens_processed).toLocaleString()} (${fmtNum(swarm.tokens_per_second)} tok/s)` : "unknown";
  const hwVal = swarm.m4_max_watts != null || swarm.peak_memory_mb != null ? `${fmtNum(swarm.m4_max_watts)} W \xB7 ${swarm.peak_memory_mb != null ? (swarm.peak_memory_mb / 1024).toFixed(1) : "unknown"} GB` : "unknown";
  return /* @__PURE__ */ jsxs12("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs12("div", { className: "bb-grid-2 bb-operator-grid", children: [
      /* @__PURE__ */ jsx12(Card3, { children: /* @__PURE__ */ jsxs12("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsxs12("div", { children: [
          /* @__PURE__ */ jsxs12(CardTitle3, { children: [
            /* @__PURE__ */ jsx12(Activity, { size: 17, "aria-hidden": "true" }),
            "Campaign activity"
          ] }),
          /* @__PURE__ */ jsxs12("div", { className: "bb-row bb-overview-state", children: [
            /* @__PURE__ */ jsx12(Badge4, { variant: swarm.is_running ? "ok" : swarm.status === "FAILED" ? "warn" : "muted", children: swarmLabel }),
            project && /* @__PURE__ */ jsxs12(Badge4, { variant: "muted", children: [
              project.scorecards_count,
              " evaluation files"
            ] })
          ] }),
          project && (project.checkpoint_path || project.base_architecture || project.model_ids.length > 0) && /* @__PURE__ */ jsxs12("details", { className: "bb-checkpoint", children: [
            /* @__PURE__ */ jsx12("summary", { children: "Checkpoint details" }),
            project.checkpoint_path && /* @__PURE__ */ jsx12("p", { className: "bb-mono bb-path", children: project.checkpoint_path }),
            project.base_architecture && /* @__PURE__ */ jsx12("p", { children: project.base_architecture }),
            project.parameters && /* @__PURE__ */ jsx12("p", { children: project.parameters }),
            project.model_ids.length > 0 && /* @__PURE__ */ jsx12("p", { children: project.model_ids.join(" \xB7 ") })
          ] }),
          project?.swarm_supported && launchReason && !swarm.is_running && /* @__PURE__ */ jsx12("p", { className: "bb-muted", children: launchReason }),
          swarmManagedElsewhere && /* @__PURE__ */ jsx12("p", { className: "bb-muted", children: "This swarm was launched outside Research Bench. Stop it in its launcher." }),
          !project?.swarm_supported && !swarm.is_running && /* @__PURE__ */ jsx12("p", { className: "bb-muted", children: "No local swarm checkpoint is linked to this campaign." })
        ] }),
        /* @__PURE__ */ jsx12("div", { className: "bb-row", children: swarm.is_running || swarmStopping ? /* @__PURE__ */ jsxs12(Btn5, { disabled: !!busy || !workerOnline || swarmStopping || swarmManagedElsewhere, onClick: () => onSwarmAction("stop"), children: [
          /* @__PURE__ */ jsx12(Square, { size: 14, "aria-hidden": "true" }),
          busy === "swarm:stop" || swarmStopping ? "Stopping\u2026" : "Stop swarm"
        ] }) : project?.swarm_supported && /* @__PURE__ */ jsxs12(Btn5, { primary: true, disabled: !!busy || !workerOnline || pauseLaunch || swarmRunningElsewhere || swarm.status === "STARTING", onClick: () => onSwarmAction("start"), children: [
          /* @__PURE__ */ jsx12(Play, { size: 14, "aria-hidden": "true" }),
          busy === "swarm:start" || swarm.status === "STARTING" ? "Starting\u2026" : "Launch swarm"
        ] }) })
      ] }) }),
      /* @__PURE__ */ jsx12(Card3, { children: /* @__PURE__ */ jsxs12("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsxs12("div", { children: [
          /* @__PURE__ */ jsxs12(CardTitle3, { children: [
            /* @__PURE__ */ jsx12(Cpu, { size: 17, "aria-hidden": "true" }),
            "Shared worker"
          ] }),
          /* @__PURE__ */ jsxs12("div", { className: "bb-row bb-overview-state", children: [
            /* @__PURE__ */ jsxs12(Badge4, { variant: workerOnline ? "ok" : "muted", children: [
              "MLX worker ",
              data.worker.state
            ] }),
            /* @__PURE__ */ jsxs12(Badge4, { variant: fusion?.local_models?.status === "online" ? "ok" : "muted", children: [
              "oMLX ",
              fusion?.local_models?.status ?? "unknown"
            ] }),
            lastSynced && /* @__PURE__ */ jsxs12("span", { className: "bb-muted bb-mono", children: [
              "Checked ",
              lastSynced
            ] })
          ] }),
          workerReason && /* @__PURE__ */ jsx12("p", { className: "bb-muted", children: workerReason })
        ] }),
        /* @__PURE__ */ jsx12("div", { className: "bb-row", children: canRequestStop ? /* @__PURE__ */ jsxs12(Btn5, { disabled: !!busy || !!workerStopBlocked || data.worker.managed === false, onClick: () => onWorkerAction("stop"), children: [
          /* @__PURE__ */ jsx12(Square, { size: 14, "aria-hidden": "true" }),
          busy === "worker:stop" ? "Stopping\u2026" : "Stop MLX Worker"
        ] }) : /* @__PURE__ */ jsxs12(Btn5, { primary: true, disabled: !!busy || workerStarting || !data.worker.mlx_python_exists, onClick: () => onWorkerAction("start"), children: [
          /* @__PURE__ */ jsx12(Play, { size: 14, "aria-hidden": "true" }),
          busy === "worker:start" || workerStarting ? "Starting\u2026" : "Start MLX Worker"
        ] }) })
      ] }) })
    ] }),
    /* @__PURE__ */ jsxs12(Card3, { children: [
      /* @__PURE__ */ jsxs12("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsxs12(CardTitle3, { children: [
          /* @__PURE__ */ jsx12(ChartNoAxesCombined, { size: 17, "aria-hidden": "true" }),
          "Evaluation receipts"
        ] }),
        /* @__PURE__ */ jsxs12(Btn5, { onClick: onOpenBenchmarks, children: [
          "Open benchmarks ",
          /* @__PURE__ */ jsx12(ArrowUpRight, { size: 14, "aria-hidden": "true" })
        ] })
      ] }),
      receipts === null || receipts && receipts.status !== "available" ? /* @__PURE__ */ jsx12("p", { className: "bb-muted", children: "Receipt ledger unavailable." }) : receipts === void 0 ? /* @__PURE__ */ jsx12("p", { className: "bb-muted", role: "status", children: "Loading recent receipts\u2026" }) : receipts.receipts.length === 0 ? /* @__PURE__ */ jsx12("p", { className: "bb-muted", children: "No receipts are linked to this campaign or its models." }) : /* @__PURE__ */ jsx12("ul", { className: "bb-overview-receipts", children: receipts.receipts.map((receipt, index) => /* @__PURE__ */ jsxs12("li", { children: [
        /* @__PURE__ */ jsxs12("div", { className: "bb-between", children: [
          /* @__PURE__ */ jsx12("strong", { title: typeof receipt.candidate_id === "string" ? receipt.candidate_id : void 0, children: receiptTitle(receipt) }),
          typeof receipt.verdict === "string" && /* @__PURE__ */ jsx12("span", { title: receipt.verdict, children: /* @__PURE__ */ jsx12(Badge4, { variant: receipt.verdict === "PASS" ? "ok" : "warn", children: receiptVerdict(receipt.verdict) }) })
        ] }),
        /* @__PURE__ */ jsx12("div", { className: "bb-muted bb-mono", children: [
          receiptTrack(receipt.track),
          receipt.campaign_match === "model" ? "Related model" : "Campaign",
          typeof receipt.n_samples === "number" ? `n=${receipt.n_samples}` : null,
          typeof receipt.git_sha === "string" ? receipt.git_sha.slice(0, 9) : null
        ].filter(Boolean).join(" \xB7 ") }),
        typeof receipt.reason === "string" && /* @__PURE__ */ jsx12("div", { className: "bb-muted bb-receipt-reason", children: receipt.reason })
      ] }, String(receipt.receipt_id || index))) })
    ] }),
    /* @__PURE__ */ jsxs12(Card3, { children: [
      /* @__PURE__ */ jsxs12(CardTitle3, { children: [
        /* @__PURE__ */ jsx12(Boxes, { size: 17, "aria-hidden": "true" }),
        "Campaign adapters"
      ] }),
      /* @__PURE__ */ jsxs12("div", { className: "bb-pipeline", children: [
        /* @__PURE__ */ jsxs12("div", { className: "bb-pipeline-stage", children: [
          /* @__PURE__ */ jsx12("strong", { children: "Staging" }),
          /* @__PURE__ */ jsx12("div", { className: "bb-mono bb-muted", children: adapters?.staging == null ? "unknown" : adapters.staging.length ? `${adapters.staging.length} staged` : "empty" })
        ] }),
        /* @__PURE__ */ jsxs12("div", { className: "bb-pipeline-stage", children: [
          /* @__PURE__ */ jsx12("strong", { children: "Promoted locally" }),
          /* @__PURE__ */ jsx12("div", { className: "bb-mono bb-muted", children: adapters == null ? "Unknown" : adapters.active == null ? "No active adapter" : typeof adapters.active === "object" && "adapter_name" in adapters.active ? String(adapters.active.adapter_name) : typeof adapters.active === "string" ? adapters.active : "Active adapter" })
        ] }),
        /* @__PURE__ */ jsxs12("div", { className: "bb-pipeline-stage", children: [
          /* @__PURE__ */ jsx12("strong", { children: "Quarantine" }),
          /* @__PURE__ */ jsxs12("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsx12("span", { className: "bb-mono bb-muted", children: adapters?.quarantine == null ? "unknown" : `${adapters.quarantine.length} quarantined` }),
            Array.isArray(adapters?.quarantine) && adapters.quarantine.length > 0 && /* @__PURE__ */ jsx12("button", { type: "button", className: "bb-chip", "aria-expanded": showQuarantine, onClick: () => setShowQuarantine((v2) => !v2), children: showQuarantine ? "Hide adapters" : "Show adapters" })
          ] })
        ] })
      ] }),
      showQuarantine && Array.isArray(adapters?.quarantine) && /* @__PURE__ */ jsx12("div", { className: "bb-notice bb-mono bb-muted", style: { marginTop: 8 }, children: adapters.quarantine.join(" \xB7 ") }),
      adapters?.serving_candidate && /* @__PURE__ */ jsxs12("div", { style: { marginTop: 10, display: "grid", gap: 4 }, children: [
        /* @__PURE__ */ jsxs12("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx12(Badge4, { variant: adapters.serving_candidate.omlx_registered ? "ok" : "warn", children: adapters.serving_candidate.omlx_registration?.state === "incompatible" ? "Incompatible with base model" : adapters.serving_candidate.omlx_registered === true ? "oMLX registration reported" : adapters.serving_candidate.omlx_registered === false ? "Not registered in oMLX" : "oMLX registration unknown" }),
          /* @__PURE__ */ jsxs12("span", { className: "bb-mono bb-muted", style: { fontSize: 12 }, children: [
            adapters.serving_candidate.adapter_name ?? "unknown",
            " \xB7 ",
            adapters.serving_candidate.base_model ?? "unknown"
          ] })
        ] }),
        adapters.serving_candidate.sha256 && /* @__PURE__ */ jsxs12("div", { className: "bb-muted", children: [
          "Recorded adapter SHA-256",
          " ",
          /* @__PURE__ */ jsx12("code", { className: "bb-mono", style: { overflowWrap: "anywhere" }, children: adapters.serving_candidate.sha256 })
        ] }),
        /* @__PURE__ */ jsx12("div", { className: "bb-muted", children: "Live oMLX adapter digest unavailable" }),
        adapters.serving_candidate.omlx_registration?.state === "incompatible" && adapters.serving_candidate.omlx_registration.detail && /* @__PURE__ */ jsx12("div", { className: "bb-muted", children: adapters.serving_candidate.omlx_registration.detail })
      ] })
    ] }),
    /* @__PURE__ */ jsxs12("details", { className: "bb-overview-disclosure", children: [
      /* @__PURE__ */ jsxs12("summary", { children: [
        "Pipeline tools ",
        /* @__PURE__ */ jsx12("span", { children: "Drafts, Drive sources and maintenance" })
      ] }),
      /* @__PURE__ */ jsxs12("div", { className: "bb-stack bb-disclosure-content", children: [
        /* @__PURE__ */ jsxs12("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsxs12(Btn5, { disabled: !!pipeBusy, onClick: () => void runPipeline("briefs", "/fusion/pipeline/briefs"), children: [
            /* @__PURE__ */ jsx12(FilePenLine, { size: 15, "aria-hidden": "true" }),
            pipeBusy === "briefs" ? "Generating\u2026" : "Generate Briefs"
          ] }),
          /* @__PURE__ */ jsxs12(Btn5, { disabled: !!pipeBusy, onClick: () => void runPipeline("sync", "/fusion/pipeline/notebook/sync"), children: [
            /* @__PURE__ */ jsx12(CloudUpload, { size: 15, "aria-hidden": "true" }),
            pipeBusy === "sync" ? "Syncing\u2026" : "Sync Drive sources"
          ] }),
          /* @__PURE__ */ jsxs12(Btn5, { disabled: !!pipeBusy, onClick: () => void runPipeline("offload", "/fusion/pipeline/offload", { dry_run: true }), children: [
            /* @__PURE__ */ jsx12(FolderSearch, { size: 15, "aria-hidden": "true" }),
            pipeBusy === "offload" ? "Scanning\u2026" : "Scan for large files"
          ] }),
          /* @__PURE__ */ jsxs12(Btn5, { disabled: !!pipeBusy, onClick: () => void runPipeline("audit", "/fusion/pipeline/audit"), children: [
            /* @__PURE__ */ jsx12(GitPullRequest, { size: 15, "aria-hidden": "true" }),
            pipeBusy === "audit" ? "Building\u2026" : "Build review pack"
          ] }),
          /* @__PURE__ */ jsxs12(
            "select",
            {
              className: "bb-select",
              "aria-label": "Export target",
              value: exportTarget,
              onChange: (e) => setExportTarget(e.target.value),
              children: [
                /* @__PURE__ */ jsx12("option", { value: "hf", children: "Hugging Face Card" }),
                /* @__PURE__ */ jsx12("option", { value: "paper", children: "Academic Paper (LaTeX)" }),
                /* @__PURE__ */ jsx12("option", { value: "linkedin", children: "LinkedIn Editorial Pack" })
              ]
            }
          ),
          /* @__PURE__ */ jsxs12(Btn5, { primary: true, disabled: !!pipeBusy, onClick: () => void runPipeline("export", "/fusion/pipeline/export", { target: exportTarget }), children: [
            /* @__PURE__ */ jsx12(FileDown, { size: 15, "aria-hidden": "true" }),
            pipeBusy === "export" ? "Staging\u2026" : "Stage draft"
          ] })
        ] }),
        pipeResult && /* @__PURE__ */ jsxs12("div", { className: "bb-feedback", role: pipeResult.error ? "alert" : "status", children: [
          /* @__PURE__ */ jsx12("div", { children: pipeResult.message }),
          pipeResult.result?.staged_path && /* @__PURE__ */ jsx12("code", { children: pipeResult.result.staged_path }),
          pipeResult.result?.output && /* @__PURE__ */ jsxs12("details", { children: [
            /* @__PURE__ */ jsx12("summary", { children: "Generator output" }),
            /* @__PURE__ */ jsx12("pre", { className: "bb-pre", children: pipeResult.result.output })
          ] }),
          pipeResult.result?.candidates?.length > 0 && /* @__PURE__ */ jsxs12("details", { children: [
            /* @__PURE__ */ jsxs12("summary", { children: [
              "Scan results (",
              pipeResult.result?.candidates.length,
              " shown)"
            ] }),
            /* @__PURE__ */ jsx12("ul", { children: pipeResult.result?.candidates.map((file, i) => /* @__PURE__ */ jsxs12("li", { children: [
              file.dir,
              "/",
              file.name,
              " \xB7 ",
              file.size_mb,
              " MB"
            ] }, i)) })
          ] })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs12("div", { className: "bb-grid-4", children: [
      /* @__PURE__ */ jsx12(StatCard, { label: "Generations", value: genVal, accent: true }),
      /* @__PURE__ */ jsx12(StatCard, { label: "Recorded flights", value: String(data.runs_count) }),
      /* @__PURE__ */ jsx12(StatCard, { label: "Swarm tokens", value: swarm.telemetry_available ? tokVal : "unknown" }),
      /* @__PURE__ */ jsx12(StatCard, { label: "Swarm hardware", value: hwVal })
    ] }),
    /* @__PURE__ */ jsxs12(Card3, { children: [
      /* @__PURE__ */ jsxs12("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
        /* @__PURE__ */ jsxs12("div", { children: [
          /* @__PURE__ */ jsx12(CardTitle3, { children: "Iteration & Promotion Ledger" }),
          /* @__PURE__ */ jsx12("div", { className: "bb-muted", children: "Campaign scorecards and promotion decisions." })
        ] }),
        /* @__PURE__ */ jsxs12(Badge4, { variant: "muted", children: [
          data.generations.length,
          " generations"
        ] })
      ] }),
      data.generations.length === 0 ? /* @__PURE__ */ jsx12(EmptyState3, { title: "No generation scorecards found", subtitle: "Select another campaign or run an evaluation." }) : /* @__PURE__ */ jsx12("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs12("table", { className: "bb-table", children: [
        /* @__PURE__ */ jsx12("thead", { children: /* @__PURE__ */ jsxs12("tr", { children: [
          /* @__PURE__ */ jsx12("th", { children: "Gen" }),
          /* @__PURE__ */ jsx12("th", { children: "Suite" }),
          /* @__PURE__ */ jsx12("th", { children: "Candidate" }),
          /* @__PURE__ */ jsx12("th", { children: "Cohort" }),
          /* @__PURE__ */ jsx12("th", { children: "Base \u2192 Champ" }),
          /* @__PURE__ */ jsx12("th", { children: "Gate" })
        ] }) }),
        /* @__PURE__ */ jsx12("tbody", { children: data.generations.map((g) => /* @__PURE__ */ jsxs12("tr", { children: [
          /* @__PURE__ */ jsxs12("td", { className: "bb-mono", children: [
            "Gen ",
            g.generation
          ] }),
          /* @__PURE__ */ jsx12("td", { className: "bb-mono", children: String(g.target_suite).toUpperCase() }),
          /* @__PURE__ */ jsx12("td", { children: g.winning_candidate }),
          /* @__PURE__ */ jsx12("td", { className: "bb-mono", children: g.winning_cohort }),
          /* @__PURE__ */ jsxs12("td", { className: "bb-mono", children: [
            fmtPct(g.baseline_score),
            " \u2192 ",
            fmtPct(g.champion_score)
          ] }),
          /* @__PURE__ */ jsx12("td", { children: /* @__PURE__ */ jsx12(Badge4, { variant: g.promoted ? "ok" : "muted", children: g.promoted ? "Promoted" : g.verdict ? String(g.verdict).replace(/_/g, " ") : "Not recorded" }) })
        ] }, String(g.generation))) })
      ] }) })
    ] }),
    /* @__PURE__ */ jsxs12("div", { className: "bb-grid-2", children: [
      /* @__PURE__ */ jsxs12(Card3, { children: [
        /* @__PURE__ */ jsxs12("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
          /* @__PURE__ */ jsxs12(CardTitle3, { children: [
            "Recorded campaign and model flights (",
            data.runs_count,
            ")"
          ] }),
          data.recent_runs.length > 5 && /* @__PURE__ */ jsx12(Btn5, { onClick: () => setShowAllRuns((v2) => !v2), children: showAllRuns ? "Top 5" : `Show all (${data.recent_runs.length})` })
        ] }),
        data.recent_runs.length === 0 ? /* @__PURE__ */ jsx12(EmptyState3, { title: "No recorded flight runs" }) : /* @__PURE__ */ jsx12("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs12("table", { className: "bb-table", children: [
          /* @__PURE__ */ jsx12("thead", { children: /* @__PURE__ */ jsxs12("tr", { children: [
            /* @__PURE__ */ jsx12("th", { children: "Run" }),
            /* @__PURE__ */ jsx12("th", { children: "Type" }),
            /* @__PURE__ */ jsx12("th", { children: "Status" })
          ] }) }),
          /* @__PURE__ */ jsx12("tbody", { children: (showAllRuns ? data.recent_runs : data.recent_runs.slice(0, 5)).map((r) => /* @__PURE__ */ jsxs12("tr", { children: [
            /* @__PURE__ */ jsxs12("td", { children: [
              /* @__PURE__ */ jsx12("div", { children: r.name || r.run_id }),
              /* @__PURE__ */ jsx12("div", { className: "bb-mono bb-muted", children: r.run_id }),
              r.campaign_match === "model" && /* @__PURE__ */ jsx12("div", { className: "bb-muted", children: "Related model" })
            ] }),
            /* @__PURE__ */ jsx12("td", { className: "bb-mono", children: r.type || "unknown" }),
            /* @__PURE__ */ jsx12("td", { children: /* @__PURE__ */ jsx12(Badge4, { variant: r.status === "COMPLETED" || r.status === "PROMOTED" ? "ok" : "muted", children: r.status || "unknown" }) })
          ] }, String(r.run_id))) })
        ] }) })
      ] }),
      /* @__PURE__ */ jsxs12("details", { className: "bb-overview-disclosure", children: [
        /* @__PURE__ */ jsx12("summary", { children: "Activity log" }),
        /* @__PURE__ */ jsx12("div", { className: "bb-disclosure-content", children: /* @__PURE__ */ jsx12("pre", { className: "bb-pre", children: data.logs.length > 0 ? data.logs.slice(-40).join("\n") : "No active log lines recorded." }) })
      ] })
    ] })
  ] });
}

// src/views/HarknessResearchTab.tsx
import { useState as useState18 } from "react";

// src/views/researchStyles.ts
var RESEARCH_STYLES = `
.bb-research :where(h2,h3,p,ul,dl,dd) { margin: 0; }
.bb-research h2 { font-size: 21px; font-weight: 650; }
.bb-research h3 { font-size: 17px; }
.bb-research-intro, .bb-research-controls { display: flex; align-items: center; flex-wrap: wrap; justify-content: space-between; gap: 10px; }
.bb-research-intro, .bb-research-detail, .bb-research-sync { padding: 16px; border: 1px solid var(--bb-border); border-radius: 12px; background: var(--bb-card); min-width: 0; }
.bb-research-intro .bb-muted, .bb-research-sync .bb-muted { margin-top: 4px; }
.bb-research-layout { display: grid; grid-template-columns: minmax(185px, .64fr) minmax(0, 1.6fr); align-items: start; gap: 12px; }
.bb-research-list { display: grid; gap: 4px; padding: 6px; list-style: none; border: 1px solid var(--bb-border); border-radius: 12px; background: var(--bb-card); min-width: 0; }
.bb-research-item { width: 100%; min-height: 50px; padding: 8px 10px; border: 1px solid transparent; border-radius: 7px; text-align: start; color: var(--bb-text); background: transparent; display: grid; gap: 2px; font: inherit; cursor: pointer; }
.bb-research-item:hover { background: var(--bb-surface); }
.bb-research-item[aria-pressed=true] { background: var(--bb-sage); border-color: var(--bb-border); }
.bb-research-item .bb-muted { font-size: 12px; }
.bb-research-detail, .bb-research-sync, .bb-research-document { display: grid; gap: 12px; min-width: 0; }
.bb-research-findings { display: grid; gap: 8px; }
.bb-research-findings > div { display: grid; gap: 3px; padding-block: 7px; border-block-start: 1px solid var(--bb-border); }
.bb-research :where(dt,summary) { font-weight: 600; }
.bb-research-findings dd { line-height: 1.5; }
.bb-research-evidence { border: 1px solid var(--bb-border); border-radius: 8px; padding-inline: 10px; }
.bb-research-evidence summary { min-height: 44px; padding-block: 11px; cursor: pointer; }
.bb-research-evidence-list { display: grid; gap: 8px; padding: 0 0 8px; list-style: none; }
.bb-research-evidence-list li { display: grid; min-width: 0; overflow-wrap: anywhere; }
.bb-research-receipt { padding: 0 0 8px; }
.bb-research-receipt-id { display: block; overflow-wrap: anywhere; }
.bb-research-document { background: var(--bb-surface); border-radius: 8px; padding: 9px; }
.bb-research-button { padding: 7px 10px; border: 1px solid var(--bb-border); border-radius: 7px; min-height: 36px; display: inline-flex; align-items: center; text-decoration: none; font: inherit; color: var(--bb-text); background: var(--bb-card); cursor: pointer; }
.bb-research-button:hover { background: var(--bb-surface); }
.bb-research-button:disabled { cursor: default; opacity: .6; }
.bb-research-evidence-link { width: fit-content; appearance: none; border: 0; padding: 0; font: inherit; text-align: start; background: none; }
.bb-research :where(button, summary, a):focus-visible { outline: 2px solid var(--bb-accent); outline-offset: 2px; }
.bb-research-phases { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 8px; }
.bb-research-phases > div { border-radius: 8px; padding: 8px; background: var(--bb-surface); display: grid; gap: 2px; align-content: start; }
.bb-desk-fields { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,210px),1fr)); gap: 12px; align-items: end; }
.bb-desk-field { display: grid; gap: 5px; font-size: 13px; font-weight: 600; min-width: 0; }
.bb-desk-field :is(input,select) { width: 100%; min-width: 0; min-height: 36px; border: 1px solid var(--bb-border); background: var(--bb-card); color: var(--bb-text); border-radius: 6px; padding: 5px 8px; font: inherit; }
.bb-desk-list { max-height: 34rem; overflow: auto; }
.bb-desk-table { overflow-x: auto; }
.bb-desk-table table { width: 100%; border-collapse: collapse; }
.bb-desk-table :is(td,th) { text-align: start; padding: 6px; border-bottom: 1px solid var(--bb-border); }
.bb-research :where(code,small,dd) { overflow-wrap: anywhere; }
@media (max-width: 660px) {
  .bb-research-layout, .bb-research-phases { grid-template-columns: minmax(0,1fr); }
  .bb-research-list { max-height: 220px; overflow: auto; }
  .bb-research-button { min-height: 44px; }
}

.bb-architecture-layers button { background:var(--bb-card); color:inherit; border:1px solid var(--bb-border); border-radius:8px; padding:6px 10px; cursor:pointer; }
.bb-architecture-layers button[aria-pressed=true] { border-color:currentColor; font-weight:650; }
.bb-architecture-layers { display:flex; flex-wrap:wrap; gap:4px; margin:10px 0; }
.bb-architecture-layers button { min-width:30px; }
.bb-research code { overflow-wrap:anywhere; }
`;

// src/views/harknessResearch.tsx
import { useAppApi as useAppApi9 } from "@kirocrew/app-sdk";
import { useEffect as useEffect10, useRef as useRef10, useState as useState13 } from "react";
import { jsx as jsx13, jsxs as jsxs13 } from "react/jsx-runtime";
var DESK = API + "/research/harkness";
function useResearch(path, revision = 0) {
  const api = useAppApi9();
  const ref = useRef10(api);
  ref.current = api;
  const [result, set] = useState13({ path: "" });
  useEffect10(() => {
    let current = true;
    if (path) {
      ref.current.get(DESK + "/" + path).then((data) => {
        if (current) set({ path, data });
      }, (error) => {
        if (current) set({ path, error: error instanceof Error ? error.message : String(error) });
      });
    }
    return () => {
      current = false;
    };
  }, [path, revision]);
  return path && result.path === path ? result : {};
}
function Feedback({ error, loading }) {
  if (error) return /* @__PURE__ */ jsx13("p", { className: "bb-warning", role: "alert", children: error });
  return loading ? /* @__PURE__ */ jsx13("p", { className: "bb-muted", role: "status", children: "Reading Harkness Studio\u2026" }) : null;
}
function StudioLink({ url, anchor, children }) {
  if (!url || !["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname)) return null;
  return /* @__PURE__ */ jsxs13("a", { className: "bb-research-button", href: url + "#" + anchor, target: "_blank", rel: "noopener noreferrer", children: [
    children,
    " \u2197"
  ] });
}

// src/views/PairedEvaluations.tsx
import { useAppApi as useAppApi11 } from "@kirocrew/app-sdk";
import { useEffect as useEffect12, useRef as useRef12, useState as useState15 } from "react";

// src/views/HarnessComparisons.tsx
import { useAppApi as useAppApi10 } from "@kirocrew/app-sdk";
import { useEffect as useEffect11, useRef as useRef11, useState as useState14 } from "react";
import { Fragment as Fragment10, jsx as jsx14, jsxs as jsxs14 } from "react/jsx-runtime";
var label = (arm) => arm.label || arm.harness + " \xB7 " + arm.model;
var pending = (status) => ["queued", "running"].includes(status);
function HarnessComparisons({ revision, enabled }) {
  const api = useAppApi10();
  const [updates, setUpdates] = useState14(0);
  const { data, error } = useResearch("harness-comparisons", revision + updates);
  const [baseId, setBase] = useState14("");
  const [testId, setTest] = useState14("");
  const [count, setCount] = useState14(1);
  const [chosen, select] = useState14("");
  const [busy, setBusy] = useState14(false);
  const inFlight = useRef11(false);
  const [failure, setFailure] = useState14("");
  const [queued, setQueued] = useState14("");
  const targets = (data?.targets ?? []).filter((t) => t.id && t.available !== false);
  const base = targets.find((t) => t.id === baseId) ?? targets[0];
  const test = targets.find((t) => t.id === testId) ?? targets.find((t) => t.id !== base?.id);
  const active = data?.runs.some((r) => pending(r.status)) || queued && !data?.runs.some((r) => r.id === queued);
  useEffect11(() => {
    if (!active) return;
    const handle = window.setInterval(() => {
      if (!document.hidden) setUpdates((i) => i + 1);
    }, 3e3);
    return () => clearInterval(handle);
  }, [active]);
  async function submit(event) {
    event.preventDefault();
    if (!enabled || inFlight.current || !base?.id || !test?.id || base.id === test.id) return;
    setBusy(true);
    inFlight.current = true;
    setFailure("");
    try {
      const result = await api.post(DESK + "/harness-comparisons", { baseline_id: base.id, candidate_id: test.id, suite_id: "workspace-reading", limit: count });
      setQueued(result.run.id);
      select(result.run.id);
      setUpdates((i) => i + 1);
    } catch (e) {
      setFailure(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
      inFlight.current = false;
    }
  }
  const run = data?.runs.find((r) => r.id === chosen) ?? data?.runs[0];
  return /* @__PURE__ */ jsxs14("section", { className: "bb-stack", children: [
    /* @__PURE__ */ jsx14("p", { children: "Compare two agent routes on the same read-only workspace tasks. Each arm uses the model shown." }),
    /* @__PURE__ */ jsx14(Feedback, { error: error || failure, loading: !data }),
    data && /* @__PURE__ */ jsxs14(Fragment10, { children: [
      /* @__PURE__ */ jsxs14("form", { className: "bb-stack", onSubmit: submit, children: [
        /* @__PURE__ */ jsxs14("div", { className: "bb-desk-fields", children: [
          /* @__PURE__ */ jsxs14("label", { className: "bb-desk-field", children: [
            "Baseline harness",
            /* @__PURE__ */ jsx14("select", { value: base?.id ?? "", onChange: (e) => setBase(e.target.value), children: targets.map((t) => /* @__PURE__ */ jsx14("option", { value: t.id, children: label(t) }, t.id)) })
          ] }),
          /* @__PURE__ */ jsxs14("label", { className: "bb-desk-field", children: [
            "Candidate harness",
            /* @__PURE__ */ jsx14("select", { value: test?.id ?? "", onChange: (e) => setTest(e.target.value), children: targets.map((t) => /* @__PURE__ */ jsx14("option", { value: t.id, children: label(t) }, t.id)) })
          ] }),
          /* @__PURE__ */ jsxs14("label", { className: "bb-desk-field", children: [
            "Workspace-reading cases",
            /* @__PURE__ */ jsx14("select", { value: count, onChange: (e) => setCount(Number(e.target.value)), children: [1, 2, 3].map((n) => /* @__PURE__ */ jsx14("option", { children: n }, n)) })
          ] })
        ] }),
        /* @__PURE__ */ jsx14("div", { children: /* @__PURE__ */ jsx14("button", { className: "bb-research-button", disabled: !enabled || !base || !test || base.id === test.id || busy, children: busy ? "Submitting\u2026" : "Compare harnesses" }) }),
        base && test && base.id === test.id && /* @__PURE__ */ jsx14("p", { className: "bb-muted", children: "Choose two different routes." }),
        !targets.length && /* @__PURE__ */ jsx14("p", { className: "bb-muted", children: "No harness targets currently available." })
      ] }),
      queued && /* @__PURE__ */ jsxs14("small", { role: "status", children: [
        "Submitted comparison \xB7 ",
        queued
      ] }),
      run && /* @__PURE__ */ jsxs14(Fragment10, { children: [
        /* @__PURE__ */ jsxs14("label", { className: "bb-desk-field", children: [
          "Harness comparison result",
          /* @__PURE__ */ jsx14("select", { value: run.id, onChange: (e) => select(e.target.value), children: data.runs.map((r) => /* @__PURE__ */ jsxs14("option", { value: r.id, children: [
            r.baseline.label,
            " vs ",
            r.candidate.label,
            " \xB7 ",
            r.status,
            " \xB7 ",
            r.id.slice(0, 8)
          ] }, r.id)) })
        ] }),
        /* @__PURE__ */ jsxs14("p", { children: [
          run.status,
          " \xB7 ",
          label(run.baseline),
          " \u2192 ",
          label(run.candidate)
        ] }),
        typeof run.summary?.pairs === "number" && /* @__PURE__ */ jsxs14("dl", { className: "bb-research-phases", children: [
          /* @__PURE__ */ jsxs14("div", { children: [
            /* @__PURE__ */ jsx14("dt", { children: "Paired cases" }),
            /* @__PURE__ */ jsx14("dd", { children: run.summary.pairs })
          ] }),
          /* @__PURE__ */ jsxs14("div", { children: [
            /* @__PURE__ */ jsx14("dt", { children: "Baseline correct" }),
            /* @__PURE__ */ jsx14("dd", { children: run.summary.baseline_correct })
          ] }),
          /* @__PURE__ */ jsxs14("div", { children: [
            /* @__PURE__ */ jsx14("dt", { children: "Candidate correct" }),
            /* @__PURE__ */ jsx14("dd", { children: run.summary.candidate_correct })
          ] })
        ] }),
        run.error && /* @__PURE__ */ jsx14("p", { role: "alert", children: run.error })
      ] })
    ] })
  ] });
}

// src/views/PairedEvaluations.tsx
import { Fragment as Fragment11, jsx as jsx15, jsxs as jsxs15 } from "react/jsx-runtime";
var percent = (n) => (n * 100).toLocaleString(void 0, { maximumFractionDigits: 1 }) + "%";
function PairedEvaluations({ candidateId, revision, enabled }) {
  const api = useAppApi11();
  const cap = useResearch("evaluation-capabilities", revision);
  const [updates, update] = useState15(0);
  const [runId, openRun] = useState15("");
  const [agentsOpen, showAgents] = useState15(false);
  const history = useResearch("evaluations", revision + updates);
  const detail = useResearch(runId ? "evaluations/" + encodeURIComponent(runId) : "", revision + updates);
  const agents = useResearch(agentsOpen ? "benchmarks" : "", revision);
  const running = history.data?.runs.some((r) => ["queued", "running", "cancelling"].includes(r.status));
  useEffect12(() => {
    if (!running) return;
    const handle = window.setInterval(() => {
      if (!document.hidden) update((i) => i + 1);
    }, 4e3);
    return () => window.clearInterval(handle);
  }, [running]);
  const [suiteId, setSuite] = useState15("core");
  const [baselineId, setBaseline] = useState15("");
  const [selectedId, setCandidate] = useState15(candidateId);
  const [count, setCount] = useState15(1);
  const [budget, setBudget] = useState15(0);
  const [layerId, setLayer] = useState15(0);
  const [mask, setMask] = useState15("");
  const [sending, setSending] = useState15(false);
  const inFlight = useRef12(false);
  const [error, fail] = useState15("");
  const [notice, acknowledge] = useState15("");
  const suite = cap.data?.suites.find((s15) => s15.id === suiteId) ?? cap.data?.suites[0];
  const targets = (cap.data?.models ?? []).filter((m) => m.available && (!suite?.study || m.kind === "checkpoint") && (!suite?.native_loss || m.native_loss_supported));
  const requestedCandidate = targets.find((m) => m.id === selectedId);
  const baseline = targets.find((m) => m.id === baselineId) ?? (requestedCandidate?.kind === "checkpoint" ? requestedCandidate : targets.find((m) => m.id !== requestedCandidate?.id)) ?? targets[0];
  const candidates = targets.filter((m) => m.kind === "checkpoint" || m.id !== baseline?.id);
  const candidate = suite?.study ? baseline : candidates.find((m) => m.id === selectedId) ?? candidates[0];
  const layers = candidate?.experts?.mask_supported && !suite?.study && !suite?.native_loss ? candidate.experts.layers : [];
  const layer = layers.find((item) => item.layer === layerId) ?? layers[0];
  const minimum = suite?.min_cases ?? 1;
  const limit = suite?.fixed_case_count ? suite.max_cases : Math.min(suite?.max_cases ?? 1, Math.max(minimum, count));
  const tunableBudget = suite && cap.data?.output_token_budget?.suite_ids.includes(suite.id) ? cap.data.output_token_budget : void 0;
  const waiting = !enabled || !baseline || !candidate || !suite || suite.available === false || sending;
  async function submit(event) {
    event.preventDefault();
    if (waiting || inFlight.current) return;
    setSending(true);
    inFlight.current = true;
    fail("");
    acknowledge("");
    try {
      const result = await api.post(DESK + "/evaluations", {
        baseline_id: baseline.id,
        candidate_id: candidate.id,
        suite_id: suite.id,
        limit,
        ...layer && mask !== "" ? { candidate_disabled_experts: { [layer.layer]: [Number(mask)] }, candidate_source_revision: candidate.experts?.comparison_source_revision } : {},
        ...tunableBudget ? { max_output_tokens: budget || tunableBudget.default } : {}
      });
      openRun(result.run.id);
      acknowledge("Evaluation queued. Follow its progress in Run history.");
      update((i) => i + 1);
    } catch (e) {
      fail(e instanceof Error ? e.message : String(e));
    } finally {
      setSending(false);
      inFlight.current = false;
    }
  }
  async function cancel(id) {
    if (inFlight.current) return;
    inFlight.current = true;
    setSending(true);
    fail("");
    try {
      await api.post(DESK + "/evaluations/" + encodeURIComponent(id) + "/cancel", {});
      update((i) => i + 1);
      acknowledge("Cancellation requested.");
    } catch (e) {
      fail(e instanceof Error ? e.message : String(e));
    } finally {
      setSending(false);
      inFlight.current = false;
    }
  }
  const run = history.data?.runs.find((r) => r.id === runId);
  const details = detail.data?.run;
  return /* @__PURE__ */ jsxs15(Fragment11, { children: [
    /* @__PURE__ */ jsxs15("article", { className: "bb-research-detail", children: [
      /* @__PURE__ */ jsx15("h3", { children: "Paired evaluation" }),
      /* @__PURE__ */ jsx15("p", { className: "bb-muted", children: "Run the same cases against a baseline and candidate. Expert changes apply to the isolated candidate." }),
      /* @__PURE__ */ jsx15(Feedback, { error: cap.error, loading: !cap.data }),
      cap.data && /* @__PURE__ */ jsxs15("form", { className: "bb-stack", onSubmit: submit, children: [
        /* @__PURE__ */ jsxs15("div", { className: "bb-desk-fields", children: [
          /* @__PURE__ */ jsxs15("label", { className: "bb-desk-field", children: [
            "Suite",
            /* @__PURE__ */ jsx15("select", { value: suite?.id ?? "", onChange: (e) => {
              setSuite(e.target.value);
              setCount(1);
              setMask("");
            }, children: cap.data.suites.map((s15) => /* @__PURE__ */ jsx15("option", { value: s15.id, disabled: s15.available === false, children: s15.label }, s15.id)) })
          ] }),
          /* @__PURE__ */ jsxs15("label", { className: "bb-desk-field", children: [
            "Cases per arm",
            /* @__PURE__ */ jsx15("input", { type: "number", value: limit, min: minimum, step: suite?.case_step ?? 1, max: suite?.max_cases, disabled: suite?.fixed_case_count, onChange: (e) => setCount(Number(e.target.value)) })
          ] }),
          /* @__PURE__ */ jsxs15("label", { className: "bb-desk-field", children: [
            "Baseline",
            /* @__PURE__ */ jsx15("select", { value: baseline?.id ?? "", onChange: (e) => setBaseline(e.target.value), children: targets.map((m) => /* @__PURE__ */ jsxs15("option", { value: m.id, children: [
              m.label,
              " \xB7 ",
              m.kind === "checkpoint" ? "checkpoint" : "route"
            ] }, m.id)) })
          ] }),
          /* @__PURE__ */ jsxs15("label", { className: "bb-desk-field", children: [
            "Candidate",
            /* @__PURE__ */ jsx15("select", { value: candidate?.id ?? "", disabled: !!suite?.study, onChange: (e) => {
              setCandidate(e.target.value);
              setMask("");
              setLayer(0);
            }, children: (suite?.study ? targets : candidates).map((m) => /* @__PURE__ */ jsxs15("option", { value: m.id, children: [
              m.label,
              " \xB7 ",
              m.kind === "checkpoint" ? "checkpoint" : "route"
            ] }, m.id)) })
          ] }),
          tunableBudget && /* @__PURE__ */ jsxs15("label", { className: "bb-desk-field", children: [
            "Output tokens per arm",
            /* @__PURE__ */ jsx15("select", { value: budget || tunableBudget.default, onChange: (e) => setBudget(Number(e.target.value)), children: tunableBudget.choices.map((n) => /* @__PURE__ */ jsx15("option", { children: n }, n)) })
          ] })
        ] }),
        (suite?.study || suite?.description) && /* @__PURE__ */ jsx15("p", { className: "bb-muted", children: suite.study ? suite.study.baseline_policy + " vs. " + suite.study.candidate_policy + " on one checkpoint." : suite.description }),
        layer && /* @__PURE__ */ jsxs15("details", { className: "bb-research-evidence", children: [
          /* @__PURE__ */ jsx15("summary", { children: "Candidate expert mask" }),
          /* @__PURE__ */ jsxs15("div", { className: "bb-desk-fields", children: [
            /* @__PURE__ */ jsxs15("label", { className: "bb-desk-field", children: [
              "Sparse layer",
              /* @__PURE__ */ jsx15("select", { value: layer.layer, onChange: (e) => {
                setLayer(Number(e.target.value));
                setMask("");
              }, children: layers.map((l) => /* @__PURE__ */ jsx15("option", { children: l.layer }, l.layer)) })
            ] }),
            /* @__PURE__ */ jsxs15("label", { className: "bb-desk-field", children: [
              "Disable expert",
              /* @__PURE__ */ jsxs15("select", { value: mask, onChange: (e) => setMask(e.target.value), children: [
                /* @__PURE__ */ jsx15("option", { value: "", children: "All enabled" }),
                layer.expert_count > layer.top_k && Array.from({ length: layer.expert_count }, (_2, id) => /* @__PURE__ */ jsxs15("option", { value: id, children: [
                  "Expert ",
                  id
                ] }, id))
              ] })
            ] })
          ] })
        ] }),
        /* @__PURE__ */ jsxs15("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx15("button", { type: "submit", className: "bb-research-button", disabled: waiting, children: sending ? "Submitting\u2026" : "Run paired evaluation" }),
          /* @__PURE__ */ jsx15(StudioLink, { url: cap.data?.studio_url, anchor: "paired-evaluation", children: "Advanced evaluation controls" })
        ] }),
        !enabled && /* @__PURE__ */ jsx15("p", { className: "bb-muted", children: "Harkness Workbench controls are disabled on this installation." }),
        (!baseline || !candidate) && /* @__PURE__ */ jsx15("p", { className: "bb-muted", children: "This suite needs two compatible local routes or a native checkpoint." })
      ] }),
      /* @__PURE__ */ jsx15(Feedback, { error }),
      notice && (!run || ["queued", "running", "cancelling"].includes(run.status)) && /* @__PURE__ */ jsx15("p", { role: "status", children: notice })
    ] }),
    /* @__PURE__ */ jsxs15("article", { className: "bb-research-detail", children: [
      /* @__PURE__ */ jsx15("h3", { children: "Run history" }),
      /* @__PURE__ */ jsx15(Feedback, { error: history.error, loading: !history.data }),
      history.data && /* @__PURE__ */ jsxs15("label", { className: "bb-desk-field", children: [
        "Recorded evaluation",
        /* @__PURE__ */ jsxs15("select", { value: runId, onChange: (e) => openRun(e.target.value), children: [
          /* @__PURE__ */ jsxs15("option", { value: "", children: [
            "Choose a run (",
            history.data.runs.length,
            ")"
          ] }),
          history.data.runs.map((r) => /* @__PURE__ */ jsxs15("option", { value: r.id, children: [
            r.run_label || r.suite_id,
            " \xB7 ",
            r.status,
            " \xB7 ",
            new Date(r.created_at).toLocaleString()
          ] }, r.id))
        ] })
      ] }),
      run && /* @__PURE__ */ jsxs15(Fragment11, { children: [
        /* @__PURE__ */ jsxs15("p", { children: [
          [run.baseline, run.candidate].filter(Boolean).join(" \u2192 "),
          run.baseline ? " \xB7 " : "",
          run.status
        ] }),
        run.overall && /* @__PURE__ */ jsxs15(Fragment11, { children: [
          /* @__PURE__ */ jsxs15("dl", { className: "bb-research-phases", children: [
            /* @__PURE__ */ jsxs15("div", { children: [
              /* @__PURE__ */ jsx15("dt", { children: "Baseline correct" }),
              /* @__PURE__ */ jsxs15("dd", { children: [
                run.overall.baseline_correct,
                " / ",
                run.overall.pairs
              ] })
            ] }),
            /* @__PURE__ */ jsxs15("div", { children: [
              /* @__PURE__ */ jsx15("dt", { children: "Candidate correct" }),
              /* @__PURE__ */ jsxs15("dd", { children: [
                run.overall.candidate_correct,
                " / ",
                run.overall.pairs
              ] })
            ] }),
            /* @__PURE__ */ jsxs15("div", { children: [
              /* @__PURE__ */ jsx15("dt", { children: "Paired changes" }),
              /* @__PURE__ */ jsxs15("dd", { children: [
                run.overall.gains,
                " gains \xB7 ",
                run.overall.losses,
                " losses"
              ] })
            ] })
          ] }),
          /* @__PURE__ */ jsxs15("p", { className: "bb-muted", children: [
            "Paired McNemar p \xB7 ",
            run.overall.mcnemar_p ?? "unavailable"
          ] })
        ] }),
        enabled && ["queued", "running"].includes(run.status) && /* @__PURE__ */ jsx15("div", { children: /* @__PURE__ */ jsx15("button", { className: "bb-research-button", disabled: sending, onClick: () => cancel(run.id), children: "Cancel this run" }) })
      ] }),
      runId && /* @__PURE__ */ jsxs15(Fragment11, { children: [
        /* @__PURE__ */ jsx15(Feedback, { error: detail.error, loading: !details }),
        details && /* @__PURE__ */ jsxs15("details", { className: "bb-research-evidence", children: [
          /* @__PURE__ */ jsx15("summary", { children: "Run data and provenance" }),
          /* @__PURE__ */ jsx15(RunRecord, { data: details })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs15("article", { className: "bb-research-detail", children: [
      /* @__PURE__ */ jsx15("h3", { children: "Harness comparisons" }),
      /* @__PURE__ */ jsx15(HarnessComparisons, { enabled, revision }),
      /* @__PURE__ */ jsx15("h3", { children: "SplitBench archive" }),
      /* @__PURE__ */ jsx15("p", { className: "bb-muted", children: "Recorded SplitBench results identify the agent and run. Compare scores within the same task set and trial protocol." }),
      /* @__PURE__ */ jsxs15("button", { className: "bb-research-button", "aria-expanded": agentsOpen, onClick: () => showAgents(!agentsOpen), children: [
        agentsOpen ? "Hide" : "Show",
        " agent benchmarks"
      ] }),
      agentsOpen && /* @__PURE__ */ jsxs15(Fragment11, { children: [
        /* @__PURE__ */ jsx15(Feedback, { error: agents.error, loading: !agents.data }),
        agents.data && /* @__PURE__ */ jsxs15("div", { className: "bb-desk-table", children: [
          /* @__PURE__ */ jsxs15("table", { children: [
            /* @__PURE__ */ jsx15("thead", { children: /* @__PURE__ */ jsxs15("tr", { children: [
              /* @__PURE__ */ jsx15("th", { children: "Agent and run" }),
              /* @__PURE__ */ jsx15("th", { children: "Scored samples" }),
              /* @__PURE__ */ jsx15("th", { children: "Score" }),
              /* @__PURE__ */ jsx15("th", { children: "Wilson interval" })
            ] }) }),
            /* @__PURE__ */ jsx15("tbody", { children: agents.data.agent_track.map((r, i) => /* @__PURE__ */ jsxs15("tr", { children: [
              /* @__PURE__ */ jsx15("td", { children: r.name }),
              /* @__PURE__ */ jsx15("td", { children: r.n_samples }),
              /* @__PURE__ */ jsx15("td", { children: typeof r.score === "number" ? percent(r.score) : "Unavailable" }),
              /* @__PURE__ */ jsx15("td", { children: r.wilson_ci?.length === 2 ? r.wilson_ci.map(percent).join(" \u2013 ") : "Unavailable" })
            ] }, i)) })
          ] }),
          !agents.data.agent_track.length && /* @__PURE__ */ jsx15("p", { children: "No agent evaluations recorded." })
        ] })
      ] })
    ] })
  ] });
}
function RunRecord({ data }) {
  const [open, setOpen] = useState15(false);
  return /* @__PURE__ */ jsx15("div", { children: open ? /* @__PURE__ */ jsx15(JsonPreview, { content: JSON.stringify(data), truncated: false }) : /* @__PURE__ */ jsx15("button", { className: "bb-research-button", onClick: () => setOpen(true), children: "Read full record" }) });
}

// src/views/ArchitectureGallery.tsx
import { useAppApi as useAppApi12 } from "@kirocrew/app-sdk";
import { useEffect as useEffect13, useRef as useRef13, useState as useState16 } from "react";

// src/views/architecture-figure.js
(function registerArchitectureFigure() {
  "use strict";
  if (customElements.get("harkness-architecture")) return;
  const NS = "http://www.w3.org/2000/svg";
  function tag(name, attrs = {}, parent, text2, svg = false) {
    const element = svg ? document.createElementNS(NS, name) : document.createElement(name);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, String(value));
    if (text2 !== void 0) element.textContent = String(text2);
    if (parent) parent.append(element);
    return element;
  }
  const draw = (parent, name, attrs, text2) => tag(name, attrs, parent, text2, true);
  const fonts = 'ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif';
  const face = 'Georgia,"Times New Roman",serif';
  const style = [
    ":host{display:block;color-scheme:light;container-type:inline-size;color:#2d2937;line-height:1.45;--violet:#65508e;--ink:#38343d;--teal:#347369;--clay:#9b592d}",
    "*{box-sizing:border-box}.paper{font-family:" + fonts + ";border:1px solid #ccc5b5;border-radius:12px;background:#faf7ed;overflow:hidden}",
    "header{padding:18px 22px 14px;display:flex;align-items:end;justify-content:space-between;gap:12px;border-bottom:1px solid #d6cebc}",
    "h2,h3,p{margin:0}h2{font:normal clamp(22px,4cqw,35px)/1.07 " + face + ";letter-spacing:-.03em;overflow-wrap:anywhere}",
    ".family,.eyebrow,.small{font:600 10px/1.5 " + fonts + ";letter-spacing:.11em;text-transform:uppercase}.family{color:#665b72}.mark{width:37px;flex-shrink:0;color:var(--violet)}",
    ".atlas{display:grid;grid-template-columns:minmax(0,.82fr) minmax(0,1.18fr);background-image:radial-gradient(#dcd5c3 .7px,transparent .8px);background-size:12px 12px}",
    ".panel{min-width:0;padding:16px 13px 10px}.panel+.panel{border-left:1px solid #d6cebc}.heading{display:flex;gap:9px;align-items:baseline;margin:0 6px 6px}.letter{font:italic 20px " + face + ";color:var(--violet)}h3{font:normal 19px/1.1 " + face + "}",
    "svg.figure{width:100%;height:auto;max-height:430px;display:block}.figure text{font-family:" + fonts + ";fill:var(--ink);pointer-events:none}.figure .label{font-weight:650;font-size:13px}.figure .micro{font-size:10px;fill:#635d66}.figure .over{font-size:9px;font-weight:650;letter-spacing:.8px;fill:#766d78}",
    ".node{cursor:pointer;outline:none}.node .shape{stroke-width:1.45}.node:hover .shape,.node:focus-visible .shape,.node[aria-pressed=true] .shape{stroke:#3c245c;stroke-width:2.8}.node[aria-pressed=true] .label{fill:#4a2d68}",
    ".wire{fill:none;stroke:#675d75;stroke-width:1.35;stroke-linecap:round;stroke-linejoin:round}.path{stroke:#477c73;stroke-dasharray:4 3}.branch{stroke:#927247}.halo{fill:#f4efe4;stroke:#d2c5ad;stroke-dasharray:3 4}.rules{display:flex;gap:13px;flex-wrap:wrap;padding:6px 18px 10px;color:#62586c;font:11px " + fonts + "}.rules span{display:inline-flex;align-items:center;gap:5px}.line{width:19px;border-top:2px solid #675d75}.line.alt{border-color:#477c73;border-top-style:dashed}",
    ".read{background:#eee8f5;border-top:1px solid #cbbfd7;padding:13px 21px 16px}.read .eyebrow{color:#6b537d}.read h3{margin:3px 0 4px;color:#3e2e4c}.read p{font-size:13px;max-width:83ch}.read code{display:block;margin-top:8px;color:#615465;overflow-wrap:anywhere;font:11px/1.5 ui-monospace,Menlo,monospace}.layers{display:flex;align-items:baseline;gap:9px;padding:0 18px 13px;font-size:12px;color:#645a68}.layers select{max-width:70%;color:#362b40;background:#faf8f3;border:1px solid #bab0be;border-radius:4px;padding:3px 6px;font:inherit}",
    "@container(max-width:610px){.atlas{grid-template-columns:1fr}.panel{padding:10px 12px}.panel+.panel{border-left:0;border-top:1px solid #d6cebc}svg.figure{max-height:315px}header{padding:14px}.heading{margin-bottom:4px}.read{padding:12px 15px}}",
    '.edge[data-purpose=weights] .wire{stroke:#396e9c;stroke-dasharray:1 3.4;stroke-width:1.75}.edge[data-purpose=reuse] .wire{stroke:#8c587e;stroke-dasharray:6 2 1 2}.line{position:relative}.rules .weight-line{border-color:#396e9c;border-top-style:dotted}.weight-line:after{content:"";position:absolute;right:-1px;top:-3px;width:3px;height:3px;background:#fff;border:1px solid #396e9c}.rules .reuse-line{border-color:#8c587e;border-top-style:dashed}.reuse-line:after{content:"\xBB";position:absolute;right:-3px;top:-8px;color:#8c587e;font:bold 12px sans-serif}',
    ".journey{background:#e8e4f0;border-block:1px solid #d5cfdf;padding:14px 21px;display:grid;grid-template-columns:1fr auto;gap:4px 14px;align-items:center}.journey .eyebrow{color:#665378}.journey h3{font-size:21px}.journey p{font-size:13px}.journey .selection{grid-column:1/-1}.controls{grid-column:2;grid-row:1/3;display:flex;gap:5px}.controls button,.rules button{border:1px solid #bfb3c7;background:#f8f6fa;color:#4d3c60;border-radius:6px;cursor:pointer;font:600 12px " + fonts + ";padding:6px 9px}.controls button:disabled{opacity:.42;cursor:default}button:focus-visible,select:focus-visible{outline:2px solid #624687;outline-offset:2px}.path-read{margin:8px 0;display:grid;grid-template-columns:1fr 1fr;gap:9px}.path-read p{padding:6px 9px;background:#ffffff75;border-left:2px solid #ab99bc}.path-read b{display:block;color:#624e76;font-size:10px;text-transform:uppercase;letter-spacing:.08em}.rules button{display:inline-flex;align-items:center;gap:6px;background:#f6f1e7;border-color:#d6ccba;font-size:11px}.rules .branch-line{border-color:#927247}.rules button[aria-pressed=true]{border-color:#71518f}.edge{cursor:pointer;outline:none}.edge .hit{fill:none;stroke:transparent;stroke-width:11;pointer-events:stroke}.edge[aria-pressed=true] .wire,.edge:hover .wire,.edge:focus .wire{stroke-width:3}.node[aria-pressed=true] .shape{filter:drop-shadow(0 1px 2px #5d437453)}.read .basis{font:600 10px " + fonts + ";color:#64506f;margin-left:8px}.panel-note{margin:0 6px 6px;color:#625b66;font-size:12px;line-height:1.35}.legend-title{margin:6px 18px;font:600 11px " + fonts + ";color:#5d5060}.read .observation{margin-top:5px}.read .observation summary{font:600 12px " + fonts + ";cursor:pointer}.scope{font-size:11px;margin:0 18px 10px;color:#615967}@container(max-width:440px){.journey{padding:10px 13px}.controls button{padding:6px}.path-read{grid-template-columns:1fr}.rules{gap:5px;padding-inline:12px}.panel-note{font-size:11px}}",
    "@media(prefers-reduced-motion:no-preference){.node .shape{transition:stroke .12s,stroke-width .12s}}"
  ].join("");
  const colors = { signal: ["#e8e1f3", "#806a9d"], memory: ["#e0eee8", "#598076"], expert: ["#f3e5cd", "#aa8150"], neutral: ["#f1ede2", "#928579"] };
  function shape(g, name, attrs, tone = "signal") {
    return draw(g, name, { fill: colors[tone][0], stroke: colors[tone][1], class: "shape", ...attrs });
  }
  function text(g, x, y, value, cls = "label", align = "middle") {
    return draw(g, "text", { x, y, class: cls, "text-anchor": align }, value);
  }
  function canvas(parent, w, h2, title) {
    const svg = draw(parent, "svg", { viewBox: "0 0 " + w + " " + h2, role: "group", "aria-label": title, class: "figure" });
    draw(svg, "title", {}, title);
    const defs = draw(svg, "defs", {});
    for (const [id, color] of [["signal", "#675d75"], ["path", "#477c73"], ["branch", "#927247"]]) {
      const marker = draw(defs, "marker", { id: "arrow-" + w + "-" + id, viewBox: "0 0 8 8", refX: 6.8, refY: 4, markerWidth: 6, markerHeight: 6, orient: "auto" });
      draw(marker, "path", { d: "M1 1L7 4L1 7", fill: "none", stroke: color, "stroke-width": 1.4 });
    }
    const weight = draw(defs, "marker", { id: "arrow-" + w + "-weights", viewBox: "0 0 8 8", refX: 6, refY: 4, markerWidth: 6, markerHeight: 6, orient: "auto" });
    draw(weight, "rect", { x: 2, y: 2, width: 4, height: 4, fill: "#fff", stroke: "#396e9c", "stroke-width": 1.4 });
    const reused = draw(defs, "marker", { id: "arrow-" + w + "-reuse", viewBox: "0 0 10 8", refX: 8, refY: 4, markerWidth: 7, markerHeight: 6, orient: "auto" });
    draw(reused, "path", { d: "M1 1L4 4L1 7M5 1L8 4L5 7", fill: "none", stroke: "#8c587e", "stroke-width": 1.3 });
    return svg;
  }
  const relations = {
    signal: ["State flow", "The hidden vector at this position", "Pass the current representation to the next operation.", "Input for the next operation"],
    residual: ["Residual path", "The incoming state", "Keep a path for earlier information alongside the update. The merge combines them as specified by this decoder.", "A state containing earlier information and the update"],
    reuse: ["Weight reuse", "Two visits to one physical block", "These visits read the same weights. Each visit receives a different place in the sequence of hidden states.", "Two visits, one stored parameter set"],
    loop: ["Recurrent path", "The state after one core pass", "Feed the updated state through the same physical core again as specified in the checkpoint configuration.", "The state supplied on the next visit"],
    weights: ["Stored weights", "A parameter in the checkpoint", "Read the learned parameter for the indicated operation. This link identifies stored data.", "Parameters used by the operation"],
    branch: ["Expert branch", "The state entering the expert mixture", "Route contributions through the indicated networks and combine their outputs. The drawing shows possible paths, not which experts fired for a particular token.", "A combined expert update"]
  };
  function relationRow(purpose) {
    const [label2, input, change, output] = relations[purpose];
    return { id: "flow-" + purpose, label: label2, value: "Diagram key", explanation: change, evidence: "Diagram convention \xB7 " + label2, input, change, output, basis: "How to read the figure" };
  }
  function wire(svg, d, kind = "signal", purpose = kind === "path" ? "residual" : kind) {
    const row = relationRow(purpose), g = draw(svg, "g", { class: "edge", role: "button", tabindex: "-1", "data-id": row.id, "data-purpose": purpose, "data-kind": kind, "aria-label": row.label, "aria-pressed": "false" });
    draw(g, "title", {}, row.label);
    const marker = purpose === "weights" || purpose === "reuse" ? purpose : kind;
    draw(g, "path", { class: "wire " + kind, d, "marker-end": "url(#arrow-" + svg.viewBox.baseVal.width + "-" + marker + ")" });
    draw(g, "path", { class: "hit", d });
    g.addEventListener("click", () => svg.selectPart(row, true));
    return g;
  }
  function interactive(svg, row, select) {
    const g = draw(svg, "g", { class: "node", role: "button", tabindex: "0", "data-id": row.id, "aria-label": row.label + " \xB7 " + row.value, "aria-pressed": "false" });
    draw(g, "title", {}, row.label + " \xB7 " + row.value);
    g.addEventListener("click", () => select(row, true, g));
    g.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        select(row, true, g);
      }
    });
    return g;
  }
  function box(svg, row, select, x, y, w, label2, subtitle, tone = "signal") {
    const g = interactive(svg, row, select);
    shape(g, "rect", { x, y, width: w, height: 40, rx: 9 }, tone);
    text(g, x + w / 2, y + 17, label2);
    text(g, x + w / 2, y + 31, subtitle, "micro");
    return g;
  }
  function landmark(parent, title, letter) {
    const panel = tag("section", { class: "panel" }, parent);
    const h2 = tag("div", { class: "heading" }, panel);
    tag("span", { class: "letter", "aria-hidden": "true" }, h2, letter);
    tag("h3", {}, h2, title);
    return panel;
  }
  function overview(parent, v2, R, select) {
    const panel = landmark(parent, "Decoder anatomy", "a");
    tag("p", { class: "panel-note" }, panel, "A decoder reads earlier tokens to score the next one. Follow one position from top to bottom.");
    const svg = canvas(panel, 284, 316, "Physical decoder from input embeddings to output scores");
    svg.selectPart = select;
    if (R.input) {
      svg.setAttribute("viewBox", "0 -53 284 369");
      const inlet = interactive(svg, R.input, select);
      shape(inlet, "rect", { x: 92, y: -46, width: 88, height: 26, rx: 13 }, "neutral");
      text(inlet, 136, -29, "Token ID");
      wire(svg, "M136 -19V11");
    }
    const stages = v2.stages.filter((s15) => ["embedding", "backbone", "final_mix", "norm", "head"].includes(s15.id));
    const both = R.final_mix && R.norm;
    const Y2 = { embedding: 37, backbone: 129, final_mix: both ? 207 : 218, norm: both ? 257 : 218, head: both ? 318 : 279 };
    const port = { embedding: [17, 60], backbone: [86, 179], final_mix: [200, 234], norm: [200, 234], head: [257, 303] };
    if (both) {
      port.final_mix = [190, 223];
      port.norm = [240, 274];
      port.head = [296, 342];
      svg.setAttribute("viewBox", R.input ? "0 -53 284 410" : "0 0 284 357");
    }
    for (let i = 1; i < stages.length; i++) wire(svg, "M136 " + (port[stages[i - 1].id][1] + 1) + "V" + (port[stages[i].id][0] - 3));
    for (const stage of stages) {
      const g = interactive(svg, stage, select), y = Y2[stage.id];
      if (stage.id === "embedding") {
        shape(g, "rect", { x: 76, y: 21, width: 120, height: 31, rx: 6 }, "memory");
        for (let i = 0; i < 8; i++) draw(g, "rect", { x: 85 + i * 13, y: 29, width: 10, height: 14, rx: 2, fill: ["#5c897c", "#a0bfb0", "#76a493", "#c4d6c6"][i % 4] });
        text(g, 136, 68, "Token embeddings");
      } else if (stage.id === "backbone") {
        for (let i = 3; i >= 0; i--) {
          const a = y - 30 + i * 12;
          shape(g, "path", { d: "M65 " + a + "l79 -18 66 20 -78 19z", fill: i === 0 ? "#d4c2ed" : colors.signal[0] });
        }
        text(g, 135, 159, "Decoder stack");
        text(g, 135, 174, stage.value, "micro");
      } else if (stage.id === "norm" || stage.id === "final_mix") {
        shape(g, "rect", { x: 77, y: y - 17, width: 118, height: 33, rx: 17 }, "neutral");
        text(g, 136, y + 4, stage.id === "norm" ? "Output norm" : "Final stream mix");
      } else {
        g.setAttribute("transform", "translate(0 " + (y - 279) + ")");
        shape(g, "rect", { x: 82, y: 258, width: 110, height: 40, rx: 5 }, "memory");
        [9, 20, 13, 28, 15, 23, 11, 18, 24, 8].forEach((height, i) => draw(g, "rect", { x: 92 + i * 9, y: 291 - height, width: 5, height, rx: 1, fill: "#658b7c" }));
        text(g, 137, 313, "Vocabulary scores");
      }
    }
    if (!stages.length) text(svg, 140, 130, "No physical topology inspected", "micro");
    if (stages.length && !R.embedding) svg.setAttribute("viewBox", "0 66 284 250");
    const width = v2.specs.find((s15) => s15.key === "hidden_size" || s15.key === "Hidden width")?.value;
    if (width && R.embedding) {
      text(svg, 210, 46, width.toLocaleString(), "micro", "start");
      text(svg, 210, 58, "channels", "micro", "start");
    }
  }
  function detail(parent, v2, R, select, layerIndex) {
    const panel = landmark(parent, "Inside the stack", "b");
    tag("p", { class: "panel-note" }, panel, v2.order ? "Read the recorded block visits in order." : R.loop ? "Follow the repeated section and the state it carries." : "Inspect the transformations inside a physical layer.");
    const svg = canvas(panel, 382, 316, "Internal components and state paths of the selected checkpoint");
    svg.selectPart = select;
    if (!R.backbone) return;
    const custom = v2.family === "harkness.custom-decoder/v1", loop = R.loop, router = R.router;
    if (custom) {
      const ids = v2.order, max = 6, shown = ids.slice(0, max);
      if (!shown.length) return;
      const spacing = Math.min(46, 233 / Math.max(1, shown.length - 1));
      text(svg, 192, 21, ids.length + " MEASURED BLOCK VISITS", "over");
      const last = /* @__PURE__ */ new Map();
      text(svg, 84, 38, "EXECUTION ORDER", "over");
      shown.forEach((id, i) => {
        const y = 55 + i * spacing, row = R["block-" + id];
        if (!row) return;
        if (i) wire(svg, "M85 " + (y - spacing + 32) + "V" + (y - 3));
        if (last.has(id)) {
          const prev = last.get(id);
          wire(svg, "M152 " + (prev + 15) + "H168V" + (y + 15) + "H156", "path", "reuse");
        }
        const g = interactive(svg, row, select);
        g.dataset.visit = String(i);
        const kind = v2.layers[id].kind;
        shape(g, "rect", { x: 18, y, width: 134, height: 31, rx: 7 }, kind === "moe" ? "expert" : kind === "ffn" ? "memory" : "signal");
        text(g, 85, y + 20, "Block " + id + " \xB7 " + { attention: "Attention", moe: "MoE", ffn: "FFN" }[kind]);
        text(svg, 13, y + 20, String(i + 1), "micro", "end");
        last.set(id, y);
      });
      const blockDiagram = draw(svg, "g", { "data-block-anatomy": "" });
      const showBlock = (index) => {
        const layer = v2.layers[index];
        if (!layer) return;
        blockDiagram.replaceChildren();
        blockDiagram.selectPart = select;
        draw(blockDiagram, "rect", { x: 182, y: 36, width: 193, height: 225, rx: 13, class: "halo" });
        text(blockDiagram, 277, 56, "INSIDE BLOCK " + index, "over");
        const base = R["block-" + index];
        const node = (key, label2, value, explanation) => ({ id: "anatomy-" + index + "-" + key, label: label2, value, explanation, evidence: "Custom decoder \xB7 Block.forward \xB7 " + layer.kind, basis: "Model implementation" });
        const norm = node("norm", "Layer normalization", "Stabilize the input", "Rescale the token\u2019s channels before computing the block update.");
        const add = node("add", "Residual addition", "Incoming state + update", "Add the block update to the incoming state, keeping an uninterrupted path for the earlier information.");
        const op = { attention: ["Causal attention", "Read earlier tokens"], ffn: ["Feed-forward", "Transform channels"], moe: ["Expert mixture", "Route, then combine"] }[layer.kind];
        const midpoint = 272;
        const path = (d, kind = "signal") => {
          const edge = wire(svg, d, kind);
          blockDiagram.append(edge);
        };
        path("M272 69V79");
        path("M272 123V147");
        path("M272 191V213");
        path("M272 69H357V226H304", "path");
        box(blockDiagram, norm, select, 209, 82, 126, "Normalize", "Token channels", "neutral");
        box(blockDiagram, base, select, 209, 150, 126, op[0], op[1], layer.kind === "moe" ? "expert" : "signal");
        const join = interactive(blockDiagram, add, select);
        shape(join, "rect", { x: 244, y: 215, width: 57, height: 23, rx: 10 }, "memory");
        text(join, midpoint, 230, "\u2295 Add", "micro");
        text(blockDiagram, 277, 252, "Updated token state", "micro");
      };
      svg.setAttribute("data-custom", "");
      svg.dataset.layer = String(layerIndex);
      svg.showPhysicalBlock = showBlock;
      showBlock(layerIndex);
      text(svg, 192, 306, ids.length > max ? "First " + max + " visits shown \xB7 " + ids.length + " total" : "Visit order from the saved forward trace", "micro");
      return;
    }
    if (loop) {
      const m = /core_start=(\d+), core_end=(\d+)/.exec(loop.evidence);
      const n = v2.layers.length;
      const segment = (key, label2, explanation) => ({ id: key, label: label2, value: "Physical layer group", explanation, evidence: loop.evidence, basis: "Checkpoint configuration" });
      const prefix = segment("prefix", "Prefix", "Run the physical layers before the recurrent core once, preparing the token state for its first shared-core visit.");
      const suffix = segment("suffix", "Suffix", "After the final core visit, run the remaining physical layers once to prepare the token for readout.");
      const groups = m ? [[prefix, "Prefix", Number(m[1]) + " physical layers"], [loop, "Shared core", loop.value], [suffix, "Suffix", n - Number(m[2]) + " physical layers"]] : [[R.backbone, "Decoder stack", R.backbone.value], [loop, "Recurrent core", loop.value]];
      const ys2 = [38, 132, 227];
      for (let i = 1; i < groups.length; i++) wire(svg, "M168 " + (ys2[i - 1] + 41) + "V" + (ys2[i] - 5));
      wire(svg, "M244 162H287Q300 162 300 149V105Q300 96 288 96H170V125", "path", "loop");
      groups.forEach(([row, title, val], i) => box(svg, row, select, 91, ys2[i], 155, title, val, i === 1 ? "memory" : "signal"));
      text(svg, 309, 134, "repeat", "micro", "start");
      text(svg, 192, 299, "Configured schedule \xB7 shared physical weights", "micro");
      return;
    }
    const selectedLayer = v2.layers[layerIndex], mix = selectedLayer && R[selectedLayer.kind];
    if (router) {
      const area = draw(svg, "rect", { x: 7, y: 19, width: 367, height: 272, rx: 15, class: "halo" });
      draw(area, "title", {}, "Illustrative decoder block");
      text(svg, 21, 37, "PHYSICAL LAYER " + (selectedLayer?.index ?? 0), "over", "start");
      const mixer = mix || R.backbone;
      box(svg, mixer, select, 85, 54, 170, mix ? mix.label : "Decoder mixer", mix ? mix.value : "Physical layer");
      const merge = R.hyper;
      const inlet = 111;
      wire(svg, "M169 94V" + inlet);
      if (merge) {
        wire(svg, "M170 44V51");
        wire(svg, "M170 44H330V122H210", "path");
        draw(svg, "circle", { cx: 170, cy: 44, r: 2.5, fill: "#477c73" });
        const g = interactive(svg, merge, select);
        shape(g, "rect", { x: 135, y: inlet, width: 70, height: 23, rx: 11 }, "memory");
        text(g, 170, 127, "Mix", "micro");
        text(svg, 292, 38, "residual state", "micro");
      }
      const start = merge ? "M170 134" : "M169 112";
      if (R.shared) {
        wire(svg, start + "V145H95V160", "branch");
        wire(svg, start + "V145H246V160", "branch");
        box(svg, router, select, 23, 164, 144, "Routed experts", router.value, "expert");
        box(svg, R.shared, select, 180, 164, 139, "Shared expert", "Gated branch", "expert");
        wire(svg, "M95 205V222H161V230", "branch");
        wire(svg, "M248 205V222H181V230", "branch");
      } else {
        wire(svg, start + "V158", "branch");
        box(svg, router, select, 92, 164, 157, "Routed experts", router.value, "expert");
        wire(svg, "M170 205V229", "branch");
      }
      const target = merge || router;
      box(svg, target, select, 103, 233, 135, merge ? "Stream update" : "Expert mixture", merge ? merge.value : "Weighted outputs", merge ? "memory" : "expert");
      if (merge) wire(svg, "M207 122H345V252H241", "path");
      const tensor = selectedLayer?.example;
      if (tensor) {
        const parameter = {
          id: "tensor-" + selectedLayer.index,
          label: "Stored layer tensor",
          value: tensor.dtype,
          explanation: "This checkpoint stores " + tensor.dtype + " values with dimensions [" + tensor.shape.join(" \xD7 ") + "]. Quantized shapes describe the packed representation.",
          evidence: "Layer " + selectedLayer.index + " \xB7 " + tensor.name
        };
        const g = interactive(svg, parameter, select);
        const trackedMix = merge && tensor.name.startsWith("attn_hyper_connection.");
        for (let i = 2; i >= 0; i--) shape(g, "path", { d: "M23 " + (108 + i * 4) + "l17 -7 18 7 -17 7z" }, "memory");
        text(g, 41, 138, "weights", "micro");
        if (trackedMix) wire(svg, "M58 115H87V122H131", "path", "weights");
      }
      return;
    }
    if (R.qwen2_residual && R.qwen2_attn && R.qwen2_ffn) {
      const merge = R.qwen2_residual;
      draw(svg, "rect", { x: 18, y: 23, width: 347, height: 264, rx: 14, class: "halo" });
      text(svg, 33, 43, "DECODER BLOCK", "over", "start");
      for (const [y, row, title] of [[61, R.qwen2_attn, "Causal attention"], [175, R.qwen2_ffn, "Gated feed-forward"]]) {
        wire(svg, "M184 " + (y - 12) + "V" + (y - 3));
        wire(svg, "M184 " + (y - 12) + "H300V" + (y + 70) + "H215", "path");
        wire(svg, "M184 " + (y + 40) + "V" + (y + 55));
        box(svg, row, select, 99, y, 170, title, "Pre-normalized input");
        const g = interactive(svg, merge, select);
        shape(g, "rect", { x: 154, y: y + 57, width: 58, height: 25, rx: 12 }, "memory");
        text(g, 183, y + 74, "\u2295 Add", "micro");
      }
      wire(svg, "M184 144V160");
      text(svg, 199, 302, "Two residual additions per decoder block", "micro");
      if (R.schedule) text(svg, 186, 315, R.schedule.value + " in the saved loop experiment", "micro");
      return;
    }
    const rows = v2.details.filter((s15) => s15.id !== "schedule").slice(0, 4);
    if (!rows.length) {
      box(svg, R.backbone, select, 78, 87, 224, "Physical decoder", R.backbone.value);
      text(svg, 190, 166, "Select a layer for stored tensor evidence.", "micro");
    }
    rows.forEach((row, i) => box(svg, row, select, 92, 39 + i * 62, 195, row.label, row.value, i % 2 ? "memory" : "signal"));
    if (R.schedule) box(svg, R.schedule, select, 85, 253, 212, "Measured layer path", R.schedule.value, "memory");
  }
  class ArchitectureFigure extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this.layerIndex = 0;
    }
    set model(v2) {
      this.view = v2;
      if (!v2) return;
      this.layerIndex = 0;
      this.stepIndex = 0;
      this.choice = v2.walkthrough?.steps?.[0] || "backbone";
      this.render();
    }
    standaloneHTML() {
      const safe = JSON.stringify(this.view).replace(/</g, "\\u003c");
      return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; script-src &apos;unsafe-inline&apos;; style-src &apos;unsafe-inline&apos;; base-uri &apos;none&apos;"><title>Checkpoint architecture</title><style>body{margin:clamp(8px,3vw,40px) auto;padding:0 10px;max-width:1080px;background:#ede9de}</style><harkness-architecture></harkness-architecture><script type="application/json" id="model">' + safe + "<\/script><script>(" + registerArchitectureFigure.toString() + ')();document.querySelector("harkness-architecture").model=JSON.parse(document.getElementById("model").textContent);<\/script></html>';
    }
    render() {
      const v2 = this.view, root = this.shadowRoot;
      root.replaceChildren();
      tag("style", {}, root, style);
      const paper = tag("article", { class: "paper" }, root);
      const header = tag("header", {}, paper), heading = tag("div", {}, header);
      tag("p", { class: "family" }, heading, v2.family);
      tag("h2", {}, heading, v2.name);
      const mark = draw(header, "svg", { viewBox: "0 0 36 35", class: "mark", "aria-hidden": "true" });
      for (let i = 0; i < 3; i++) draw(mark, "path", { d: "M3 " + (11 + i * 6) + "L18 " + (4 + i * 6) + "L33 " + (11 + i * 6) + "L18 " + (18 + i * 6) + "Z", fill: "none", stroke: "currentColor", "stroke-width": 1.5 });
      const guide = v2.walkthrough || { steps: [], components: {} };
      const R = Object.fromEntries([...v2.stages, ...v2.details].map((row) => [row.id, row]));
      if (guide.components.input) R.input = { id: "input", label: "Token ID", value: "One sequence position", explanation: guide.components.input.change, evidence: "Conceptual input for this architecture" };
      let followStep = () => {
      };
      if (guide.steps.length) {
        const journey = tag("section", { class: "journey", "aria-label": "Token walkthrough" }, paper);
        const counter = tag("p", { class: "eyebrow" }, journey);
        const heading2 = tag("h3", {}, journey), controls = tag("div", { class: "controls" }, journey);
        const prev = tag("button", { type: "button", "aria-label": "Previous token step" }, controls, "\u2190 Back");
        const next = tag("button", { type: "button", "aria-label": "Next token step" }, controls, "Next \u2192");
        const sentence = tag("p", { class: "selection", "aria-live": "polite" }, journey);
        const stepAt = (i) => {
          this.stepIndex = i;
          const id = guide.steps[i], item = R[id];
          counter.textContent = "Follow one token \xB7 " + (i + 1) + " / " + guide.steps.length;
          heading2.textContent = item.label;
          if (id.startsWith("block-")) {
            const visit = i - guide.steps.indexOf("backbone");
            heading2.textContent += " \xB7 visit " + visit + " of " + v2.order.length;
          }
          sentence.textContent = guide.components[id].change;
          prev.disabled = i === 0;
          next.disabled = i === guide.steps.length - 1;
        };
        followStep = (id) => {
          const i = guide.steps.indexOf(id);
          if (i >= 0) stepAt(id === guide.steps[this.stepIndex] ? this.stepIndex : i);
        };
        const move = (delta) => {
          stepAt(this.stepIndex + delta);
          choose(R[guide.steps[this.stepIndex]]);
        };
        prev.onclick = () => move(-1);
        next.onclick = () => move(1);
        stepAt(this.stepIndex);
      }
      const atlas = tag("div", { class: "atlas" }, paper);
      let read;
      const choose = (row, follow = false, origin) => {
        this.choice = row.id;
        if (origin?.hasAttribute("data-visit")) {
          const visit = Number(origin.dataset.visit), ordinal = guide.steps.indexOf("backbone") + 1 + visit;
          if (guide.steps[ordinal] === row.id) this.stepIndex = ordinal;
        }
        followStep(row.id);
        if (row.id.startsWith("block-")) {
          const index = Number(row.id.slice(6)), diagram = atlas.querySelector("svg[data-custom]");
          if (diagram && diagram.dataset.layer !== String(index)) {
            diagram.dataset.layer = String(index);
            diagram.showPhysicalBlock(index);
            this.layerIndex = index;
            const picker = root.querySelector('[aria-label="Illustrated physical layer"]');
            if (picker) picker.value = String(index);
          }
        }
        for (const n of root.querySelectorAll("[data-id]")) n.setAttribute("aria-pressed", String(n.dataset.id === row.id && (!n.hasAttribute("data-visit") || Number(n.dataset.visit) === this.stepIndex - guide.steps.indexOf("backbone") - 1)));
        if (!read) return;
        read.replaceChildren();
        const info = guide.components[row.id] || row;
        const eyebrow = tag("p", { class: "eyebrow" }, read, "Component detail");
        if (info.basis) tag("span", { class: "basis" }, eyebrow, info.basis);
        tag("h3", {}, read, row.label);
        tag("p", {}, read, row.explanation);
        if (info.input) {
          const facts = tag("div", { class: "path-read" }, read);
          for (const [key, value] of [["Receives", info.input], ["Produces", info.output]]) {
            const field = tag("p", {}, facts);
            tag("b", {}, field, key);
            field.append(value);
          }
        }
        if (row.id === "router") {
          const router = draw(read, "svg", { viewBox: "0 0 345 54", role: "img", "aria-label": "Router scores flow to selected experts and a weighted output", style: "display:block;width:min(100%,400px);height:auto;margin-top:8px" });
          for (const d of ["M62 27H99", "M139 27L168 11H194", "M139 27L168 43H194", "M232 11H243L269 27", "M232 43H243L269 27"]) draw(router, "path", { d, fill: "none", stroke: "#927247", "stroke-width": 1.4 });
          for (const [x, y, w, label2] of [[6, 17, 56, "Scores"], [99, 17, 43, "Top-k"], [193, 1, 39, "E\u1D62"], [193, 33, 39, "E\u2C7C"], [269, 17, 70, "Weighted \u03A3"]]) {
            shape(router, "rect", { x, y, width: w, height: 20, rx: 4 }, "expert");
            draw(router, "text", { x: x + w / 2, y: y + 14, "text-anchor": "middle", fill: "#503e30", "font-size": 11, "font-family": fonts }, label2);
          }
        }
        tag("code", {}, read, row.evidence);
        const detailMenu = root.querySelector("select[data-components]");
        if (detailMenu) {
          if (!Object.hasOwn(R, row.id)) {
            R[row.id] = row;
            tag("option", { value: row.id }, detailMenu, row.label);
          }
          detailMenu.value = row.id;
        }
        if (follow && this.clientWidth < 611) read.scrollIntoView({ block: "nearest" });
      };
      overview(atlas, v2, R, choose);
      detail(atlas, v2, R, choose, this.layerIndex);
      if (v2.stages.length) {
        const wrap = tag("label", { class: "layers" }, paper, "Explore component ");
        const menu = tag("select", { "aria-label": "Illustrated component", "data-components": "" }, wrap);
        for (const row of Object.values(R)) tag("option", { value: row.id }, menu, row.label);
        menu.addEventListener("change", () => choose(R[menu.value], true));
      }
      if (v2.layers?.length) {
        const wraps = tag("label", { class: "layers" }, paper, "Inspect physical layer ");
        const select = tag("select", { "aria-label": "Illustrated physical layer" }, wraps);
        v2.layers.forEach((l2, i) => tag("option", { value: i }, select, l2.index + " \xB7 " + String(l2.kind).replaceAll("_", " ")));
        select.value = String(this.layerIndex);
        select.addEventListener("change", () => {
          this.layerIndex = Number(select.value);
          this.choice = "layer";
          this.render();
          this.shadowRoot.querySelector('[aria-label="Illustrated physical layer"]')?.focus();
        });
      }
      const edges = [...atlas.querySelectorAll(".edge")];
      if (edges.length) {
        tag("p", { class: "legend-title" }, paper, "Trace an arrow");
        const legend = tag("div", { class: "rules" }, paper);
        for (const purpose of new Set(edges.map((edge) => edge.dataset.purpose))) {
          const row = relationRow(purpose), kind = edges.find((e) => e.dataset.purpose === purpose).dataset.kind;
          const item = tag("button", { type: "button", "data-id": row.id, "aria-pressed": "false" }, legend);
          tag("i", { class: "line " + (purpose === "weights" ? "weight-line" : purpose === "reuse" ? "reuse-line" : kind === "path" ? "alt" : kind === "branch" ? "branch-line" : "") }, item);
          item.append(row.label);
          item.onclick = () => choose(row, true);
        }
      }
      tag("p", { class: "scope" }, paper, v2.scope + (R.head ? " Diagram colors and score bars are illustrative." : ""));
      read = tag("aside", { class: "read", "aria-live": "polite" }, paper);
      const l = v2.layers?.[this.layerIndex];
      if (this.choice === "layer" && l) {
        choose({ id: "layer", label: "Layer " + l.index + " \xB7 " + l.kind, explanation: [l.feed_forward, l.visits == null ? "" : l.visits + " measured visits", l.tensor_count == null ? "" : l.tensor_count + " stored tensor headers"].filter(Boolean).join(" \xB7 "), evidence: l.example ? l.example.name + " \xB7 " + l.example.dtype + " [" + l.example.shape.join(" \xD7 ") + "]" : v2.scope });
      } else if (R[this.choice] || R.backbone) choose(R[this.choice] || R.backbone);
      else {
        read.textContent = v2.scope;
      }
      if (v2.comparison) {
        const compare = tag("details", { class: "read" }, paper);
        const changes = v2.comparison.changes ?? [];
        tag("summary", {}, compare, "Compare with " + v2.comparison.base + " \xB7 " + changes.length + " changed fields");
        for (const c of changes) {
          tag("p", {}, compare, c.field);
          tag("code", {}, compare, JSON.stringify(c.base) + " \u2192 " + JSON.stringify(c.variant));
        }
      }
      paper.onkeydown = (e) => {
        if (!["ArrowDown", "ArrowUp", "ArrowLeft", "ArrowRight"].includes(e.key) || !e.target?.matches(".node")) return;
        e.preventDefault();
        const nodes = [...root.querySelectorAll(".node")], index = nodes.indexOf(e.target), step = ["ArrowDown", "ArrowRight"].includes(e.key) ? 1 : -1;
        const next = nodes[(index + step + nodes.length) % nodes.length];
        next.focus();
        next.dispatchEvent(new Event("click"));
      };
    }
  }
  customElements.define("harkness-architecture", ArchitectureFigure);
})();

// src/views/ArchitectureGallery.tsx
import { Fragment as Fragment12, jsx as jsx16, jsxs as jsxs16 } from "react/jsx-runtime";
function CheckpointFigure({ model }) {
  const host = useRef13(null);
  useEffect13(() => {
    const figure = document.createElement("harkness-architecture");
    figure.model = model;
    host.current?.replaceChildren(figure);
    return () => figure.remove();
  }, [model]);
  function saveFigure() {
    const figure = host.current?.querySelector("harkness-architecture");
    if (!figure) return;
    const url = URL.createObjectURL(new Blob([figure.standaloneHTML()], { type: "text/html;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = (model.name.replace(/[^\p{L}\p{N}._-]+/gu, "-").slice(0, 100) || "checkpoint") + "-architecture.html";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1e3);
  }
  return /* @__PURE__ */ jsxs16(Fragment12, { children: [
    /* @__PURE__ */ jsx16("div", { ref: host }),
    /* @__PURE__ */ jsx16("button", { type: "button", className: "bb-btn", onClick: saveFigure, children: "Save interactive figure" })
  ] });
}
function DesignBuilder({ enabled, onComplete }) {
  const api = useAppApi12();
  const [blocks, setBlocks] = useState16("attention, moe, ffn");
  const [order, setOrder] = useState16("0, 1, 1, 2");
  const [run, setRun] = useState16(""), [pending2, setPending] = useState16(false), [error, setError] = useState16("");
  const [tick, setTick] = useState16(0);
  const state = useResearch(run ? "evaluations/" + encodeURIComponent(run) : "", tick);
  const status = state.data?.run.status;
  useEffect13(() => {
    if (!run || state.error) return;
    if (status === "completed") {
      onComplete("design-" + run);
      setRun("");
      return;
    }
    if (["failed", "cancelled"].includes(status ?? "")) {
      setError(state.data?.run.error || status);
      setRun("");
      return;
    }
    const timer = window.setTimeout(() => setTick((n) => n + 1), 1200);
    return () => window.clearTimeout(timer);
  }, [run, status, tick, state.error, state.data, onComplete]);
  async function submit() {
    const kinds = blocks.split(",").map((s15) => s15.trim());
    const ids = order.split(",").map((s15) => s15.trim());
    if (kinds.length > 16 || kinds.some((k) => !["attention", "ffn", "moe"].includes(k)) || ids.length > 64 || ids.some((i) => !/^\d+$/.test(i) || Number(i) >= kinds.length)) {
      setError("Use 1\u201316 physical blocks and up to 64 valid block indices in execution order.");
      return;
    }
    setError("");
    setPending(true);
    try {
      const result = await api.post(DESK + "/architecture-studies", {
        suite_id: "custom-decoder-v1",
        recipe: { schema: "harkness.custom-decoder/v1", width: 24, heads: 3, experts: 4, top_k: 2, blocks: kinds, order: ids.map(Number) }
      });
      setRun(result.run.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setPending(false);
    }
  }
  return /* @__PURE__ */ jsxs16("details", { className: "bb-research-detail", children: [
    /* @__PURE__ */ jsx16("summary", { children: "Build a custom decoder" }),
    /* @__PURE__ */ jsxs16("div", { className: "bb-stack", children: [
      /* @__PURE__ */ jsx16("p", { children: "Train a 24-channel decoder on a local CPU. Repeat a block index to reuse its weights." }),
      /* @__PURE__ */ jsxs16("label", { className: "bb-desk-field", children: [
        "Physical blocks \xB7 attention, moe, ffn",
        /* @__PURE__ */ jsx16("input", { value: blocks, onChange: (e) => setBlocks(e.target.value) })
      ] }),
      /* @__PURE__ */ jsxs16("label", { className: "bb-desk-field", children: [
        "Execution order \xB7 zero-based indices",
        /* @__PURE__ */ jsx16("input", { value: order, onChange: (e) => setOrder(e.target.value) })
      ] }),
      /* @__PURE__ */ jsx16("div", { children: /* @__PURE__ */ jsx16("button", { className: "bb-research-button", disabled: !enabled || pending2 || Boolean(run), onClick: submit, children: "Train and verify design" }) }),
      !enabled && /* @__PURE__ */ jsx16("p", { className: "bb-muted", children: "Enable Harkness Workbench controls to train a design." }),
      run && /* @__PURE__ */ jsxs16("p", { role: "status", children: [
        "Custom decoder \xB7 ",
        status || "queued"
      ] }),
      /* @__PURE__ */ jsx16(Feedback, { error: error || state.error, loading: false }),
      run && state.error && /* @__PURE__ */ jsx16("button", { className: "bb-research-button", onClick: () => setTick((n) => n + 1), children: "Retry status" })
    ] })
  ] });
}
function ArchitectureGallery({ revision, enabled, initialId = "" }) {
  const [localRevision, refresh] = useState16(0);
  const catalog = useResearch("architecture-inventory", revision + localRevision);
  const [id, pick] = useState16(initialId), [base, setBase] = useState16("");
  const [layerIndex, setLayer] = useState16(0);
  const result = useResearch(id ? "architecture-view?id=" + encodeURIComponent(id) + (base ? "&base=" + encodeURIComponent(base) : "") : "", revision + localRevision);
  const view = result.data;
  const layer = view?.layers[layerIndex];
  const options = catalog.data?.architectures.map((e) => /* @__PURE__ */ jsxs16("option", { value: e.id, children: [
    e.name,
    " \xB7 ",
    e.kind
  ] }, e.id));
  function choose(value) {
    pick(value);
    setLayer(0);
  }
  return /* @__PURE__ */ jsxs16("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs16("section", { className: "bb-research-detail bb-stack", children: [
      /* @__PURE__ */ jsx16("h3", { children: "Architecture gallery" }),
      /* @__PURE__ */ jsx16(Feedback, { error: catalog.error, loading: !catalog.data }),
      /* @__PURE__ */ jsxs16("div", { className: "bb-desk-fields", children: [
        /* @__PURE__ */ jsxs16("label", { className: "bb-desk-field", children: [
          "Checkpoint or trained design",
          /* @__PURE__ */ jsxs16("select", { "aria-label": "Checkpoint or trained design", value: id, onChange: (e) => choose(e.target.value), children: [
            /* @__PURE__ */ jsx16("option", { value: "", children: "Choose a checkpoint" }),
            options
          ] })
        ] }),
        /* @__PURE__ */ jsxs16("label", { className: "bb-desk-field", children: [
          "Comparison base",
          /* @__PURE__ */ jsxs16("select", { "aria-label": "Comparison base", value: base, onChange: (e) => setBase(e.target.value), children: [
            /* @__PURE__ */ jsx16("option", { value: "", children: "None" }),
            options
          ] })
        ] })
      ] }),
      catalog.data && !catalog.data.architectures.length && /* @__PURE__ */ jsx16("p", { children: "No local checkpoints or completed designs found." }),
      id && /* @__PURE__ */ jsx16(Feedback, { error: result.error, loading: !view }),
      view && /* @__PURE__ */ jsxs16(Fragment12, { children: [
        /* @__PURE__ */ jsx16(CheckpointFigure, { model: view }),
        /* @__PURE__ */ jsx16("dl", { className: "bb-research-phases", children: view.specs.map((s15) => /* @__PURE__ */ jsxs16("div", { children: [
          /* @__PURE__ */ jsx16("dt", { children: s15.label }),
          /* @__PURE__ */ jsx16("dd", { children: s15.value.toLocaleString() })
        ] }, s15.key)) }),
        layer && /* @__PURE__ */ jsxs16("details", { className: "bb-research-evidence", children: [
          /* @__PURE__ */ jsxs16("summary", { children: [
            view.layers.length,
            " physical layers"
          ] }),
          /* @__PURE__ */ jsx16("div", { className: "bb-architecture-layers", "aria-label": "Physical layer index", children: view.layers.map((l, i) => /* @__PURE__ */ jsx16("button", { type: "button", "aria-label": "Layer " + l.index, "aria-pressed": i === layerIndex, onClick: () => setLayer(i), children: l.index }, l.index)) }),
          /* @__PURE__ */ jsxs16("p", { children: [
            "Layer ",
            layer.index,
            " \xB7 ",
            layer.kind,
            layer.feed_forward ? " \xB7 " + layer.feed_forward : "",
            layer.visits != null ? " \xB7 " + layer.visits + " measured visits" : "",
            layer.tensor_count != null ? " \xB7 " + layer.tensor_count + " tensor headers" : ""
          ] }),
          layer.example && /* @__PURE__ */ jsx16("p", { children: /* @__PURE__ */ jsxs16("code", { children: [
            layer.example.name,
            " \xB7 ",
            layer.example.dtype,
            " \xB7 [",
            layer.example.shape.join(" \xD7 "),
            "]"
          ] }) })
        ] }),
        /* @__PURE__ */ jsxs16("details", { className: "bb-research-evidence", children: [
          /* @__PURE__ */ jsx16("summary", { children: view.identity_label }),
          /* @__PURE__ */ jsx16("code", { children: view.identity })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsx16(DesignBuilder, { enabled, onComplete: (value) => {
      refresh((n) => n + 1);
      choose(value);
    } })
  ] });
}

// src/views/KnowledgeMap.tsx
import { useEffect as useEffect14, useRef as useRef14, useState as useState17 } from "react";

// src/views/knowledge-map.js
(() => {
  if (customElements.get("harkness-knowledge-map")) return;
  const svgNS = "http://www.w3.org/2000/svg";
  const tones = {
    Study: "#ceb4ff",
    Entity: "#90d9ca",
    Reference: "#a4cafa",
    Evidence: "#edc58b",
    Imported: "#edafce"
  };
  function element(tag, text, cls) {
    const node = document.createElement(tag);
    if (text !== void 0) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function svg(tag, attrs, value) {
    const e = document.createElementNS(svgNS, tag);
    for (const [k, v2] of Object.entries(attrs)) e.setAttribute(k, String(v2));
    if (value !== void 0) e.textContent = value;
    return e;
  }
  function button(label2, fn2, title) {
    const b2 = element("button", label2);
    b2.type = "button";
    b2.onclick = fn2;
    if (title) b2.title = title;
    return b2;
  }
  function shorten(value, n) {
    const chars = Array.from(value);
    return chars.length > n ? chars.slice(0, n - 1).join("") + "\u2026" : value;
  }
  function titleLines(text, width) {
    const chunks = [];
    let line = "";
    for (const word of text.split(/\s+/)) {
      if (line && (line + " " + word).length > width) {
        chunks.push(line);
        line = "";
      }
      line = line ? line + " " + word : word;
    }
    if (line) chunks.push(line);
    if (chunks.length > 2) chunks[1] = shorten(chunks.slice(1).join(" "), width);
    return chunks.slice(0, 2).map((s15) => shorten(s15, width));
  }
  const styles = `
    :host{display:block;color:#ede8f3;color-scheme:dark;font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
    *{box-sizing:border-box}.frame{border:1px solid #494052;border-radius:14px;overflow:hidden;background:#17141e}
    header{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:16px 18px;border-bottom:1px solid #393241}
    h2{margin:0 auto 0 0;font:500 27px/1.15 Georgia,serif;letter-spacing:-.03em}
    .search{position:relative;min-width:170px;width:clamp(170px,35%,350px)}
    input,button{font:inherit;color:inherit}input{width:100%;border:1px solid #554b60;border-radius:7px;background:#211c29;padding:7px 10px}
    button{border:1px solid #494051;background:#211d28;border-radius:6px;padding:5px 9px;cursor:pointer}
    button:hover{border-color:#b8a0d4;background:#332a3f}button:disabled{opacity:.42;cursor:default}
    button:focus-visible,input:focus-visible{outline:2px solid #dfb9ff;outline-offset:2px}
    button[aria-pressed=true]{background:#4b365f;color:#f2ddff;border-color:#805a9e}
    .results{position:absolute;top:100%;left:0;min-width:100%;width:min(310px,80vw);max-height:250px;overflow:auto;z-index:3;display:grid;background:#241e2e;border-radius:6px;box-shadow:0 12px 25px #07050c99}
    .results:empty{display:none}.results button{text-align:left;border:0;border-bottom:1px solid #393242;border-radius:0;padding:8px 10px}.results small{display:block}
    .bar,.legend,.pages{display:flex;align-items:center;flex-wrap:wrap;gap:7px;padding:8px 14px}
    .bar{border-bottom:1px solid #312936;background:#1f1a26}.bar .hops{display:flex;gap:3px;margin-left:auto}
    .body{display:grid;grid-template-columns:minmax(0,1fr) minmax(190px,24%)}.board{min-width:0;background:#141119}
    .plot{overflow:auto;background:radial-gradient(ellipse at 30% 45%,#2d213a88,transparent 65%),radial-gradient(#473b50 0.75px,transparent 1px);background-size:auto,16px 16px}
    .plot svg{display:block;width:100%;min-width:0;min-height:240px;max-height:60vh}
    .inspector{padding:16px 14px;border-left:1px solid #393241;max-height:62vh;overflow:auto}
    h3{margin:3px 0 9px;font:500 20px/1.2 Georgia,serif;overflow-wrap:anywhere}
    h4{margin:18px 0 5px;font-size:12px;font-weight:600;line-height:1.4}.detail{font-size:12px;white-space:pre-line;overflow-wrap:anywhere;color:#cbc2d3}
    small,.count,.legend,.pages{color:#b4a9bf;font-size:12px}.pages{min-height:30px}
    .legend{border-top:1px solid #332a3b;gap:6px 13px}.kind{font-weight:600;font-size:11px;letter-spacing:.045em}
    .legend span{white-space:nowrap}.linkList{display:grid;gap:4px}.linkList button{text-align:left;font-size:12px}.linkList small{display:block;font-size:10px}
    .node{cursor:pointer;outline:none}.node:focus rect,.node:hover rect{stroke:#f3e3ff;stroke-width:2}.node text{pointer-events:none}
    .pages strong{color:#e5dce9}.limited{padding:6px 14px;color:#edc58b;font-size:12px}
    @container (max-width:740px){.body{grid-template-columns:1fr}.inspector{max-height:min(390px,56vh);border-left:0;border-top:1px solid #393241}.plot svg{max-height:50vh}}
    .edge{cursor:pointer;outline:none}.edge .hit{fill:none;stroke:transparent;stroke-width:18;vector-effect:non-scaling-stroke;pointer-events:stroke}
    .edge:focus .stroke,.edge:hover .stroke,.edge[aria-pressed=true] .stroke{stroke:#ead3ff;stroke-width:2.5;stroke-opacity:1}.edge:focus text,.edge:hover text{fill:white}
    .edgeDetail{display:grid;gap:6px;margin:12px 0}.edgeDetail p{margin:0;color:#ddd2e7}.edgeDetail small{display:block;color:#b9adc4}
    .neighbor-pages{display:flex;align-items:center;justify-content:space-between;gap:4px;flex-wrap:wrap;margin:2px 0 7px}.neighbor-pages span{font-size:12px;color:#d4c6df}.neighbor-pages .controls{display:flex;gap:3px}.neighbor-pages button{padding:3px 6px;font-size:12px}.pages[hidden]{display:none}
    .linkList .relation{margin-top:3px;color:#c5b8d0}.linkList .direction{color:#e2c7fa}
    .wrap{container-type:inline-size}
    @media(prefers-reduced-motion:no-preference){.node{animation:appear .14s ease-out}@keyframes appear{from{opacity:.88}to{opacity:1}}}
  `;
  class KnowledgeMap2 extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this.depth = 1;
      this.page = 0;
      this.trail = [];
      const style = element("style", styles), wrap = element("div", void 0, "wrap"), frame = element("div", void 0, "frame");
      this.shadowRoot.append(style, wrap);
      wrap.append(frame);
      const head = element("header");
      head.append(element("h2", "Knowledge graph"));
      const searchWrap = element("div", void 0, "search");
      this.search = element("input");
      this.search.type = "search";
      this.search.placeholder = "Find a node or alias\u2026";
      this.search.setAttribute("aria-label", "Find a node or alias");
      this.results = element("div", void 0, "results");
      this.results.setAttribute("aria-label", "Search results");
      searchWrap.append(this.search, this.results);
      head.append(searchWrap);
      this.search.oninput = () => this.showResults();
      this.search.onkeydown = (e) => {
        if (e.key === "ArrowDown") {
          this.results.querySelector("button")?.focus();
          e.preventDefault();
        }
        if (e.key === "Enter") {
          this.results.querySelector("button")?.click();
          e.preventDefault();
        }
        if (e.key === "Escape" && this.search.value) {
          this.clearSearch();
          e.preventDefault();
          e.stopPropagation();
        }
      };
      this.results.onkeydown = (e) => {
        const buttons = [...this.results.querySelectorAll("button")], i = buttons.indexOf(this.shadowRoot.activeElement);
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
          buttons[Math.min(
            buttons.length - 1,
            Math.max(0, i + (e.key === "ArrowDown" ? 1 : -1))
          )]?.focus();
          e.preventDefault();
        }
        if (e.key === "Escape") {
          this.clearSearch();
          this.search.focus();
          e.preventDefault();
          e.stopPropagation();
        }
      };
      this.bar = element("div", void 0, "bar");
      const body = element("div", void 0, "body"), board = element("div", void 0, "board");
      this.plot = element("div", void 0, "plot");
      this.pages = element("div", void 0, "pages");
      this.reader = element("aside", void 0, "inspector");
      this.reader.setAttribute("aria-label", "Selected node and connections");
      this.legend = element("div", void 0, "legend");
      this.notice = element("div", void 0, "limited");
      board.append(this.plot, this.pages);
      body.append(board, this.reader);
      frame.append(head, this.bar, body, this.legend, this.notice);
    }
    connectedCallback() {
      this.resize = new ResizeObserver((entries) => {
        const compact = entries[0].contentRect.width < 550;
        if (compact !== this.compact) {
          this.compact = compact;
          this.draw();
        }
      });
      this.resize.observe(this);
    }
    disconnectedCallback() {
      this.resize?.disconnect();
    }
    set model(data) {
      if (!data || !Array.isArray(data.nodes) || !Array.isArray(data.edges))
        return;
      this.data = data;
      this.trail = [];
      this.page = 0;
      this.depth = 1;
      this.focusIndex = data.focus ?? 0;
      this.adj = data.nodes.map(() => []);
      this.edgeCount = 0;
      for (const row of data.edges) {
        if (!Array.isArray(row) || !Number.isInteger(row[0]) || !Number.isInteger(row[1]) || !this.adj[row[0]] || !this.adj[row[1]])
          continue;
        this.adj[row[0]].push(row);
        if (row[0] !== row[1]) this.adj[row[1]].push(row);
        this.edgeCount++;
      }
      this.clearSearch();
      this.draw();
    }
    clearSearch() {
      this.search.value = "";
      this.results.replaceChildren();
    }
    showResults() {
      const term = this.search.value.trim().toLocaleLowerCase();
      this.results.replaceChildren();
      if (!term || !this.data) return;
      const matches = this.data.nodes.map((n, i) => ({
        n,
        i,
        values: [n.name, n.id, ...n.aliases].map(
          (v2) => v2.toLocaleLowerCase()
        )
      })).filter((row) => row.values.some((v2) => v2.includes(term))).sort(
        (a, b2) => Number(b2.values.includes(term)) - Number(a.values.includes(term))
      );
      for (const { n, i } of matches.slice(0, 25)) {
        const b2 = button(n.name, () => {
          this.go(i);
          this.search.focus();
        });
        b2.append(element("small", n.kind));
        this.results.append(b2);
      }
      if (!matches.length)
        this.results.append(element("small", "No matching node in this map."));
    }
    go(id) {
      if (!this.data.nodes[id]) return;
      if (id !== this.focusIndex) {
        this.trail.push(this.focusIndex);
        this.focusIndex = id;
      }
      this.page = 0;
      this.clearSearch();
      this.draw();
    }
    neighbors(id) {
      const ids = /* @__PURE__ */ new Map();
      for (const edge of this.adj[id] ?? []) {
        const other = edge[0] === id ? edge[1] : edge[0];
        if (!ids.has(other)) ids.set(other, []);
        ids.get(other).push(edge);
      }
      return [...ids.entries()];
    }
    inspectEdges(edges, control) {
      const nodes = this.data.nodes;
      this.plot.querySelectorAll(".edge").forEach(
        (item) => item.setAttribute("aria-pressed", String(item === control))
      );
      const reader = this.reader;
      reader.replaceChildren(element("span", "Relationship", "kind"));
      const [from, to] = edges[0];
      const heading = element(
        "h3",
        nodes[from].name + (edges[0][4] ? " \u2194 " : " \u2192 ") + nodes[to].name
      );
      reader.append(heading);
      const details = element("div", void 0, "edgeDetail");
      for (const [origin, target, verb, source, mutual] of edges) {
        const sentence = element(
          "p",
          nodes[origin].name + " " + verb + " " + nodes[target].name
        );
        sentence.append(
          element("small", (mutual ? "Both directions \xB7 " : "") + source)
        );
        details.append(sentence);
      }
      reader.append(details);
      const actions = element("div", void 0, "linkList");
      for (const index of /* @__PURE__ */ new Set([from, to]))
        actions.append(
          button("Open " + nodes[index].name, () => this.go(index))
        );
      actions.append(
        button("Return to selected node", () => {
          this.draw();
          this.plot.querySelector('[data-pair="' + from + "-" + to + '"]')?.focus();
        })
      );
      reader.append(actions);
      reader.scrollTop = 0;
      if (this.compact) reader.scrollIntoView({ block: "nearest" });
    }
    draw() {
      if (!this.data) return;
      const { nodes } = this.data, n = nodes[this.focusIndex];
      this.plot.replaceChildren();
      this.reader.replaceChildren();
      this.bar.replaceChildren();
      this.legend.replaceChildren();
      this.pages.replaceChildren();
      this.notice.hidden = true;
      if (!n) {
        this.plot.append(element("p", "No nodes available."));
        return;
      }
      const back = button("\u2190 Back", () => {
        if (this.trail.length) {
          this.focusIndex = this.trail.pop();
          this.page = 0;
          this.draw();
        }
      });
      back.disabled = !this.trail.length;
      const neighbors = this.neighbors(this.focusIndex);
      const counter = element(
        "span",
        neighbors.length + " connected " + (neighbors.length === 1 ? "node" : "nodes"),
        "count"
      );
      this.bar.append(back, counter);
      const hops = element("div", void 0, "hops");
      for (const k of [1, 2]) {
        const b2 = button(k + " " + (k === 1 ? "hop" : "hops"), () => {
          this.depth = k;
          this.draw();
        });
        b2.setAttribute("aria-pressed", String(k === this.depth));
        hops.append(b2);
      }
      this.bar.append(hops);
      const pageSize = 4, shown = neighbors.slice(
        this.page * pageSize,
        (this.page + 1) * pageSize
      );
      const narrow = this.compact;
      const height = narrow ? Math.max(170, shown.length * 84 + 128) : Math.max(230, shown.length * 90 + 48);
      const width = narrow ? 380 : this.depth === 1 ? 700 : 930, cardWidth = narrow ? 151 : this.depth === 1 ? 211 : 181;
      const diagram = svg("svg", {
        viewBox: `0 0 ${width} ${height}`,
        role: "group",
        "aria-label": "Directed connections for " + n.name
      });
      const defs = svg("defs", {}), marker = svg("marker", {
        id: "head",
        viewBox: "0 0 8 8",
        refX: "7",
        refY: "4",
        markerWidth: "6",
        markerHeight: "6",
        orient: "auto-start-reverse"
      });
      marker.append(
        svg("path", {
          d: "M 0 0 L 8 4 L 0 8",
          fill: "none",
          stroke: "#cab3de",
          "stroke-width": "1.4"
        })
      );
      defs.append(marker);
      diagram.append(defs);
      const positions = /* @__PURE__ */ new Map([
        [
          this.focusIndex,
          { x: narrow ? 20 : 22, y: narrow ? 12 : height / 2 - 29 }
        ]
      ]), selectedEdges = /* @__PURE__ */ new Set();
      shown.forEach(([id, edges], i) => {
        if (id !== this.focusIndex)
          positions.set(id, {
            x: narrow ? this.depth === 1 ? 195 : 37 : this.depth === 1 ? width - cardWidth - 22 : 365,
            y: narrow ? 116 + 84 * i : 18 + 90 * i
          });
        edges.forEach((e) => selectedEdges.add(e));
      });
      if (this.depth === 2) {
        const direct = new Set(neighbors.map(([index]) => index));
        shown.forEach(([id], i) => {
          const candidates = this.neighbors(id).filter(
            ([child]) => !positions.has(child) && !direct.has(child)
          );
          if (candidates.length) {
            const [child, edges] = candidates[0];
            positions.set(child, {
              x: width - cardWidth - (narrow ? 8 : 22),
              y: narrow ? 116 + i * 84 : 18 + i * 90
            });
            edges.forEach((e) => selectedEdges.add(e));
          }
        });
      }
      for (const id of positions.keys())
        for (const edge of this.adj[id]) {
          if (positions.has(edge[0]) && positions.has(edge[1]))
            selectedEdges.add(edge);
        }
      const pairs = /* @__PURE__ */ new Map();
      for (const e of selectedEdges) {
        const key = e[0] + ":" + e[1];
        if (!pairs.has(key)) pairs.set(key, []);
        pairs.get(key).push(e);
      }
      const cards = svg("g", {}), paths = svg("g", {});
      for (const edges of pairs.values()) {
        const [from, to, relation, source, mutual] = edges[0], a = positions.get(from), b2 = positions.get(to);
        const reverse = a.x > b2.x;
        let d, lx, ly;
        if (from === to) {
          const x = a.x + cardWidth * 0.7;
          const above = a.y >= 34;
          const y = above ? a.y : a.y + 58;
          const controlY = y + (above ? -32 : 32);
          d = `M ${x - 32} ${y} C ${x - 44} ${controlY} ${x + 24} ${controlY} ${x} ${y}`;
          lx = x - 11;
          ly = y + (above ? -18 : 20);
        } else if (narrow && (from === this.focusIndex || to === this.focusIndex)) {
          const root = positions.get(this.focusIndex), tgt = from === this.focusIndex ? b2 : a, rx = root.x + 17, ry = root.y + 58, tx = tgt.x, ty = tgt.y + 29, spine = 10;
          const forward = `M ${rx} ${ry} Q ${rx} ${ry + 9} ${spine} ${ry + 14} L ${spine} ${ty - 8} Q ${spine} ${ty} ${spine + 8} ${ty} L ${tx} ${ty}`;
          const backward = `M ${tx} ${ty} L ${spine + 8} ${ty} Q ${spine} ${ty} ${spine} ${ty - 8} L ${spine} ${ry + 14} Q ${rx} ${ry + 9} ${rx} ${ry}`;
          d = from === this.focusIndex ? forward : backward;
          if (this.depth === 1) {
            lx = (spine + tx) / 2;
            ly = ty - 5;
          }
        } else if (a.x === b2.x) {
          const x = a.x + cardWidth, y = a.y + 29, by = b2.y + 29;
          d = `M ${x} ${y} C ${x + 18} ${y} ${x + 18} ${by} ${x} ${by}`;
        } else {
          const x = a.x + (reverse ? 0 : cardWidth), y = a.y + 29, bx = b2.x + (reverse ? cardWidth : 0), by = b2.y + 29;
          const mid = (x + bx) / 2;
          d = `M ${x} ${y} C ${mid} ${y} ${mid} ${by} ${bx} ${by}`;
          lx = reverse ? x + (bx - x) * 0.28 : x + (bx - x) * 0.72;
          ly = reverse ? y + (by - y) * 0.19 - 5 : y + (by - y) * 0.81 - 5;
        }
        const path = svg("path", {
          d,
          fill: "none",
          stroke: "#b49ac7",
          "stroke-opacity": ".75",
          "stroke-width": "1.5",
          "marker-end": "url(#head)"
        });
        if (mutual) {
          path.setAttribute("marker-start", "url(#head)");
          path.setAttribute("stroke-dasharray", "4 3");
        }
        path.append(
          svg(
            "title",
            {},
            nodes[from].name + " " + relation + " " + nodes[to].name + " \xB7 " + source
          )
        );
        const edgeControl = svg("g", {
          class: "edge",
          role: "button",
          tabindex: "0",
          "aria-pressed": "false",
          "data-pair": from + "-" + to,
          "aria-label": "Inspect relationship: " + nodes[from].name + " " + relation + " " + nodes[to].name
        });
        path.setAttribute("class", "stroke");
        edgeControl.append(path, svg("path", { class: "hit", d }));
        edgeControl.onclick = () => this.inspectEdges(edges, edgeControl);
        edgeControl.onkeydown = (e) => {
          if (e.key === " " || e.key === "Enter") {
            e.preventDefault();
            this.inspectEdges(edges, edgeControl);
            this.reader.querySelector("button")?.focus();
          }
        };
        paths.append(edgeControl);
        if (lx !== void 0 && (!narrow || this.depth === 1)) {
          const label2 = shorten(relation, this.depth === 1 ? 23 : 15) + (edges.length > 1 ? " +" + (edges.length - 1) : "");
          edgeControl.append(
            svg(
              "text",
              {
                x: lx,
                y: ly,
                "text-anchor": "middle",
                fill: "#d3c4dd",
                "font-size": "10",
                stroke: "#17131d",
                "stroke-width": "4",
                "paint-order": "stroke",
                "stroke-linejoin": "round"
              },
              label2
            )
          );
        }
      }
      for (const [id, p] of positions) {
        const node = nodes[id], color = tones[node.kind] || "#b7afbf", focus = id === this.focusIndex;
        const g = svg("g", {
          class: "node",
          role: "button",
          tabindex: "0",
          "aria-label": node.kind + " \xB7 " + node.name,
          transform: `translate(${p.x} ${p.y})`
        });
        g.append(
          svg("title", {}, node.name),
          svg("rect", {
            width: cardWidth,
            height: 58,
            rx: 9,
            fill: focus ? "#392a46" : "#241f2b",
            stroke: focus ? "#d9b8ff" : "#66596f",
            "stroke-width": focus ? 2 : 1
          }),
          svg("circle", { cx: 13, cy: 14, r: 3.3, fill: color }),
          svg(
            "text",
            {
              x: 22,
              y: 18,
              fill: color,
              "font-size": "10",
              "font-weight": "600"
            },
            node.kind + (focus ? " \xB7 SELECTED" : "")
          )
        );
        titleLines(
          node.name,
          narrow ? 19 : cardWidth === 211 ? 27 : 23
        ).forEach(
          (line, i) => g.append(
            svg(
              "text",
              {
                x: 11,
                y: 36 + 14 * i,
                fill: "#f2edf5",
                "font-size": "13",
                "font-weight": focus ? "650" : "500"
              },
              line
            )
          )
        );
        g.onclick = () => this.go(id);
        g.onkeydown = (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            this.go(id);
            this.search.focus();
          }
        };
        cards.append(g);
      }
      diagram.append(paths, cards);
      this.plot.append(diagram);
      if (this.depth === 2)
        this.pages.append(
          element(
            "small",
            "One further neighbor per visible branch. Select a node to explore all its connections."
          )
        );
      this.pages.hidden = !this.pages.childElementCount;
      const kind = element("span", n.kind, "kind");
      kind.style.color = tones[n.kind] || "#cbbdd5";
      this.reader.append(kind, element("h3", n.name));
      if (n.aliases.length)
        this.reader.append(
          element("small", "Also known as " + n.aliases.join(", "))
        );
      this.reader.append(
        element(
          "p",
          n.detail.split("\n").filter(
            (line) => !n.aliases.length || line !== "Also known as " + n.aliases.join(", ")
          ).join("\n") + (n.detail_truncated ? "\u2026" : ""),
          "detail"
        )
      );
      const list = element("div", void 0, "linkList");
      this.reader.append(element("h4", "Connections"));
      if (neighbors.length) {
        const nav = element("div", void 0, "neighbor-pages");
        const range = neighbors.length > pageSize ? `${this.page * pageSize + 1}\u2013${this.page * pageSize + shown.length} of ${neighbors.length} neighbors` : `${neighbors.length} ${neighbors.length === 1 ? "neighbor" : "neighbors"}`;
        const count = element("span", range);
        count.setAttribute("role", "status");
        nav.append(count);
        if (neighbors.length > pageSize) {
          const change = (offset) => {
            this.page += offset;
            this.draw();
            this.reader.querySelector(".neighbor-pages button:not(:disabled)")?.focus();
          };
          const controls = element("div", void 0, "controls");
          const prev = button(
            "\u2039 Previous",
            () => change(-1),
            "Previous neighbors"
          );
          const next = button("Next \u203A", () => change(1), "Next neighbors");
          prev.disabled = this.page === 0;
          next.disabled = (this.page + 1) * pageSize >= neighbors.length;
          controls.append(prev, next);
          nav.append(controls);
        }
        this.reader.append(nav);
      }
      this.reader.append(list);
      for (const [other, edges] of shown) {
        const b2 = button(nodes[other].name, () => this.go(other));
        b2.setAttribute("data-neighbor", String(other));
        for (const [origin, , rel, source, mutual] of edges) {
          const direction = mutual ? "\u2194" : origin === this.focusIndex ? "\u2192" : "\u2190";
          const label2 = element("small", void 0, "relation");
          const arrow = element("span", direction + " ", "direction");
          arrow.setAttribute(
            "aria-label",
            mutual ? "Both directions" : origin === this.focusIndex ? "Outgoing" : "Incoming"
          );
          label2.append(arrow, rel + " \xB7 " + source);
          b2.append(label2);
        }
        list.append(b2);
      }
      if (!neighbors.length)
        list.append(element("small", "No recorded connections."));
      this.legend.append(
        element(
          "small",
          "Arrow points from subject to object. Select a line for its source."
        )
      );
      for (const kind2 of new Set(
        [...positions.keys()].map((id) => nodes[id].kind)
      )) {
        const label2 = element("span", "\u25CF " + kind2);
        label2.style.color = tones[kind2] || "#cbbdd5";
        this.legend.append(label2);
      }
      if (nodes.length < this.data.total_nodes || this.edgeCount < this.data.total_edges) {
        this.notice.textContent = `Showing a local map of ${nodes.length} of ${this.data.total_nodes} nodes and ${this.edgeCount} of ${this.data.total_edges} relationships. Search the explorer to open a different neighborhood.`;
        this.notice.hidden = false;
      }
    }
  }
  customElements.define("harkness-knowledge-map", KnowledgeMap2);
})();

// src/views/KnowledgeMap.tsx
import { jsx as jsx17, jsxs as jsxs17 } from "react/jsx-runtime";
function KnowledgeMap({ revision }) {
  const [focus, setFocus] = useState17("");
  const [value, setValue] = useState17("");
  const [query, setQuery] = useState17("");
  const { data, error } = useResearch(
    "knowledge-graph" + (focus ? "?focus=" + encodeURIComponent(focus) : ""),
    revision
  );
  const found = useResearch(
    query ? "knowledge-graph?q=" + encodeURIComponent(query) : "",
    revision
  );
  const host = useRef14(null);
  useEffect14(() => {
    if (!data || !host.current) return;
    const map = document.createElement(
      "harkness-knowledge-map"
    );
    map.model = data;
    host.current.replaceChildren(map);
    return () => map.remove();
  }, [data]);
  return /* @__PURE__ */ jsxs17("section", { children: [
    /* @__PURE__ */ jsx17(Feedback, { loading: !data, error }),
    data && data.total_nodes > data.nodes.length && /* @__PURE__ */ jsxs17(
      "form",
      {
        onSubmit: (e) => {
          e.preventDefault();
          setQuery(value.trim());
        },
        children: [
          /* @__PURE__ */ jsxs17("label", { className: "bb-desk-field", children: [
            "Search the complete graph",
            /* @__PURE__ */ jsx17(
              "input",
              {
                type: "search",
                value,
                onChange: (e) => setValue(e.target.value)
              }
            )
          ] }),
          /* @__PURE__ */ jsx17("button", { className: "bb-research-button", type: "submit", children: "Search" }),
          found.data && found.data.total > found.data.matches.length && /* @__PURE__ */ jsxs17("small", { children: [
            "Showing the first ",
            found.data.matches.length,
            " of ",
            found.data.total,
            " matches. Refine your search to see others."
          ] }),
          found.error && /* @__PURE__ */ jsx17("p", { role: "alert", children: found.error }),
          found.data && (found.data.matches.length ? found.data.matches.map((n) => /* @__PURE__ */ jsxs17(
            "button",
            {
              type: "button",
              onClick: () => {
                setFocus(n.id);
                setQuery("");
                setValue("");
              },
              children: [
                n.name,
                " \xB7 ",
                n.kind
              ]
            },
            n.id
          )) : /* @__PURE__ */ jsx17("small", { children: "No matches" }))
        ]
      }
    ),
    /* @__PURE__ */ jsx17("div", { ref: host })
  ] });
}

// src/views/HarknessResearchTab.tsx
import { Fragment as Fragment13, jsx as jsx18, jsxs as jsxs18 } from "react/jsx-runtime";
var tabs = ["Status", "Research knowledge", "Graph", "Architecture", "Experts", "Evaluations"];
function Status({ revision }) {
  const { data, error } = useResearch("overview", revision);
  const receipt = data?.latest_eval_receipt;
  return /* @__PURE__ */ jsxs18("article", { className: "bb-research-detail", children: [
    /* @__PURE__ */ jsx18("h3", { children: "Runtime and promotion" }),
    /* @__PURE__ */ jsx18(Feedback, { error, loading: !data }),
    data && /* @__PURE__ */ jsxs18(Fragment13, { children: [
      /* @__PURE__ */ jsxs18("dl", { className: "bb-research-phases", children: [
        /* @__PURE__ */ jsxs18("div", { children: [
          /* @__PURE__ */ jsx18("dt", { children: "Local serving" }),
          /* @__PURE__ */ jsx18("dd", { children: data.local_models?.status ?? "Unknown" })
        ] }),
        /* @__PURE__ */ jsxs18("div", { children: [
          /* @__PURE__ */ jsx18("dt", { children: "Active adapter" }),
          /* @__PURE__ */ jsx18("dd", { children: data.adapter_pipeline?.active?.adapter_name ?? "None reported" })
        ] }),
        /* @__PURE__ */ jsxs18("div", { children: [
          /* @__PURE__ */ jsx18("dt", { children: "Adapter queue" }),
          /* @__PURE__ */ jsxs18("dd", { children: [
            data.adapter_pipeline?.staged?.length ?? "Unknown",
            " staged \xB7 ",
            data.adapter_pipeline?.quarantined?.length ?? "Unknown",
            " quarantined"
          ] })
        ] })
      ] }),
      /* @__PURE__ */ jsx18("h3", { children: "Resident models" }),
      data.local_models?.resident_routes?.length ? /* @__PURE__ */ jsx18("ul", { children: data.local_models.resident_routes.map((item) => /* @__PURE__ */ jsxs18("li", { children: [
        item.id,
        " \xB7 ",
        item.state
      ] }, item.id)) }) : /* @__PURE__ */ jsx18("p", { className: "bb-muted", children: "No resident model reported." }),
      /* @__PURE__ */ jsx18("h3", { children: "Latest evaluation receipt" }),
      receipt ? /* @__PURE__ */ jsxs18(Fragment13, { children: [
        /* @__PURE__ */ jsxs18("p", { children: [
          receipt.verdict ?? "Verdict unavailable",
          " \xB7 ",
          receipt.n_samples ?? "Unknown",
          " samples"
        ] }),
        /* @__PURE__ */ jsx18("p", { children: receipt.reason }),
        /* @__PURE__ */ jsx18("small", { className: "bb-muted", children: receipt.receipt_id })
      ] }) : /* @__PURE__ */ jsx18("p", { className: "bb-muted", children: "No receipt reported." })
    ] })
  ] });
}
function Knowledge({ revision, discuss }) {
  const { data, error } = useResearch("topics", revision);
  const [term, setTerm] = useState18("");
  const [number, select] = useState18(1);
  const visible = (data?.topics ?? []).filter((item2) => (item2.title + " " + item2.status + " " + item2.purpose).toLowerCase().includes(term.trim().toLowerCase()));
  const item = visible.find((item2) => item2.number === number) ?? visible[0];
  return /* @__PURE__ */ jsxs18(Fragment13, { children: [
    /* @__PURE__ */ jsx18(Feedback, { error, loading: !data }),
    data && /* @__PURE__ */ jsxs18(Fragment13, { children: [
      /* @__PURE__ */ jsxs18("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsxs18("label", { className: "bb-desk-field", children: [
          "Find a research topic",
          /* @__PURE__ */ jsx18("input", { type: "search", value: term, onChange: (event) => setTerm(event.target.value), placeholder: "Search title, purpose or status" })
        ] }),
        /* @__PURE__ */ jsxs18("span", { className: "bb-muted", children: [
          visible.length,
          " of ",
          data.topics.length,
          " topics"
        ] })
      ] }),
      !item ? /* @__PURE__ */ jsx18("p", { children: "No topics match this search." }) : /* @__PURE__ */ jsxs18("div", { className: "bb-research-layout", children: [
        /* @__PURE__ */ jsx18("ul", { className: "bb-research-list bb-desk-list", children: visible.map((t) => /* @__PURE__ */ jsx18("li", { children: /* @__PURE__ */ jsxs18("button", { className: "bb-research-item", "aria-pressed": t.number === item.number, onClick: () => select(t.number), children: [
          /* @__PURE__ */ jsx18("strong", { children: t.title }),
          /* @__PURE__ */ jsx18("span", { className: "bb-muted", children: t.status })
        ] }) }, t.number)) }),
        /* @__PURE__ */ jsxs18("article", { className: "bb-research-detail", children: [
          /* @__PURE__ */ jsx18("h3", { children: item.title }),
          /* @__PURE__ */ jsx18("p", { children: item.purpose }),
          /* @__PURE__ */ jsx18("dl", { className: "bb-research-findings", children: [["Implementation status", item.status], ["Observed finding", item.finding], ["Still to verify", item.remaining], ["Study", item.study]].filter(([, v2]) => v2).map(([k, v2]) => /* @__PURE__ */ jsxs18("div", { children: [
            /* @__PURE__ */ jsx18("dt", { children: k }),
            /* @__PURE__ */ jsx18("dd", { children: v2 })
          ] }, k)) }),
          item.sources?.length > 0 && /* @__PURE__ */ jsxs18("div", { children: [
            /* @__PURE__ */ jsx18("strong", { children: "Primary sources" }),
            /* @__PURE__ */ jsx18("ul", { children: item.sources.filter((s15) => /^https?:\/\//i.test(s15.url)).map((s15, i) => /* @__PURE__ */ jsx18("li", { children: /* @__PURE__ */ jsx18("a", { href: s15.url, target: "_blank", rel: "noopener noreferrer", children: s15.label }) }, i)) })
          ] }),
          item.receipts?.length > 0 && /* @__PURE__ */ jsxs18("details", { className: "bb-research-evidence", children: [
            /* @__PURE__ */ jsxs18("summary", { children: [
              "Study receipts (",
              item.receipts.length,
              ")"
            ] }),
            item.receipts.map((r) => /* @__PURE__ */ jsxs18("div", { className: "bb-stack", children: [
              /* @__PURE__ */ jsx18("strong", { children: r.title }),
              /* @__PURE__ */ jsx18("code", { children: r.id }),
              r.sha256 && /* @__PURE__ */ jsxs18("small", { children: [
                "SHA-256 \xB7 ",
                r.sha256
              ] }),
              r.command && /* @__PURE__ */ jsx18("code", { children: r.command })
            ] }, r.id))
          ] }),
          discuss && /* @__PURE__ */ jsx18("button", { className: "bb-research-button", onClick: () => discuss("Review the evidence for " + item.title + ".\n" + item.finding + "\nOpen question: " + item.remaining + "\nReceipts: " + item.receipts.map((r) => r.id).join(", ")), children: "Discuss this evidence in Harkness" })
        ] })
      ] }),
      /* @__PURE__ */ jsxs18("small", { className: "bb-muted", children: [
        "Research catalog SHA-256 \xB7 ",
        data.sha256
      ] })
    ] })
  ] });
}
function Vault({ revision }) {
  const [open, toggle] = useState18(false);
  const [query, search] = useState18("");
  const [id, select] = useState18("");
  const list = useResearch(open ? "vault" : "", revision);
  const docs = list.data?.documents.filter((d) => (d.title + " " + d.source_group).toLowerCase().includes(query.trim().toLowerCase())) ?? [];
  const selected = docs.find((d) => d.id === id);
  const doc = useResearch(open && selected?.readable ? "doc?id=" + encodeURIComponent(selected.id) : "", revision);
  return /* @__PURE__ */ jsxs18("section", { className: "bb-research-detail", children: [
    /* @__PURE__ */ jsx18("h3", { children: "Studio knowledge vault" }),
    /* @__PURE__ */ jsx18("div", { children: /* @__PURE__ */ jsx18("button", { className: "bb-research-button", "aria-expanded": open, onClick: () => toggle(!open), children: open ? "Close document browser" : "Browse Studio documents" }) }),
    open && /* @__PURE__ */ jsxs18(Fragment13, { children: [
      /* @__PURE__ */ jsx18(Feedback, { error: list.error, loading: !list.data }),
      list.data && /* @__PURE__ */ jsxs18(Fragment13, { children: [
        /* @__PURE__ */ jsxs18("label", { className: "bb-desk-field", children: [
          "Find a document",
          /* @__PURE__ */ jsx18("input", { type: "search", value: query, onChange: (e) => search(e.target.value), placeholder: "Title or source collection" })
        ] }),
        /* @__PURE__ */ jsxs18("label", { className: "bb-desk-field", children: [
          "Vault document",
          /* @__PURE__ */ jsxs18("select", { value: selected?.id ?? "", onChange: (e) => select(e.target.value), children: [
            /* @__PURE__ */ jsxs18("option", { value: "", children: [
              "Choose a document (",
              docs.length,
              ")"
            ] }),
            docs.map((d) => /* @__PURE__ */ jsxs18("option", { value: d.id, children: [
              d.source_group,
              " \xB7 ",
              d.title
            ] }, d.id))
          ] })
        ] }),
        selected && /* @__PURE__ */ jsxs18(Fragment13, { children: [
          /* @__PURE__ */ jsxs18("p", { className: "bb-muted", children: [
            selected.visibility,
            selected.readable ? "" : " \xB7 Preview unavailable for this format."
          ] }),
          /* @__PURE__ */ jsx18(Feedback, { error: doc.error, loading: selected.readable && !doc.data }),
          doc.data && /* @__PURE__ */ jsx18(MarkdownReader, { content: doc.data.content, relPath: selected.id.split(":").slice(1).join(":") })
        ] })
      ] })
    ] })
  ] });
}
function Experts({ revision, configure, inspect }) {
  const cap = useResearch("evaluation-capabilities", revision);
  const live = useResearch("expert-activation", revision);
  const [id, pick] = useState18("");
  const [layerIndex, setLayer] = useState18(0);
  const [mapOpen, toggleMap] = useState18(false);
  const model = cap.data?.models.find((m) => m.id === id) ?? cap.data?.models.find((m) => m.experts?.mask_supported) ?? cap.data?.models[0];
  const layers = model?.experts?.layers ?? [];
  const layer = layers.find((item) => item.layer === layerIndex) ?? layers[0];
  const map = useResearch(mapOpen && model?.kind === "checkpoint" ? "checkpoint-map?id=" + encodeURIComponent(model.id) : "", revision);
  const [mapIndex, pickMapLayer] = useState18(0);
  const mapLayer = map.data?.layers[mapIndex] ?? map.data?.layers[0];
  return /* @__PURE__ */ jsxs18("article", { className: "bb-research-detail", children: [
    /* @__PURE__ */ jsx18("h3", { children: "Model and expert inventory" }),
    /* @__PURE__ */ jsx18(Feedback, { error: cap.error, loading: !cap.data }),
    cap.data && !model && /* @__PURE__ */ jsx18("p", { children: "No models reported by Studio." }),
    model && /* @__PURE__ */ jsxs18(Fragment13, { children: [
      /* @__PURE__ */ jsxs18("label", { className: "bb-desk-field", children: [
        "Model or checkpoint",
        /* @__PURE__ */ jsx18("select", { value: model.id, onChange: (e) => {
          pick(e.target.value);
          setLayer(0);
          pickMapLayer(0);
          toggleMap(false);
        }, children: cap.data.models.map((m) => /* @__PURE__ */ jsxs18("option", { value: m.id, children: [
          m.label,
          " \xB7 ",
          m.kind === "checkpoint" ? "checkpoint" : "serving route"
        ] }, m.id)) })
      ] }),
      /* @__PURE__ */ jsx18("p", { children: model.unavailable_reason || model.experts?.explanation || "No expert inventory reported." }),
      /* @__PURE__ */ jsxs18("dl", { className: "bb-research-phases", children: [
        /* @__PURE__ */ jsxs18("div", { children: [
          /* @__PURE__ */ jsx18("dt", { children: "Architecture" }),
          /* @__PURE__ */ jsx18("dd", { children: model.model_type || "Unreported" })
        ] }),
        /* @__PURE__ */ jsxs18("div", { children: [
          /* @__PURE__ */ jsx18("dt", { children: "Expert inspection" }),
          /* @__PURE__ */ jsx18("dd", { children: model.experts?.status ?? "Unavailable" })
        ] }),
        /* @__PURE__ */ jsxs18("div", { children: [
          /* @__PURE__ */ jsx18("dt", { children: "Mask control" }),
          /* @__PURE__ */ jsx18("dd", { children: model.experts?.mask_supported ? "Isolated candidate" : "Unavailable" })
        ] })
      ] }),
      layer && /* @__PURE__ */ jsxs18("div", { className: "bb-desk-fields", children: [
        /* @__PURE__ */ jsxs18("label", { className: "bb-desk-field", children: [
          "Routed layer",
          /* @__PURE__ */ jsx18("select", { value: layer.layer, onChange: (e) => setLayer(Number(e.target.value)), children: layers.map((l) => /* @__PURE__ */ jsx18("option", { value: l.layer, children: l.layer }, l.layer)) })
        ] }),
        /* @__PURE__ */ jsxs18("p", { children: [
          layer.expert_count,
          " routed experts \xB7 ",
          layer.top_k,
          " selected per token"
        ] })
      ] }),
      /* @__PURE__ */ jsxs18("div", { className: "bb-row", children: [
        model.kind === "checkpoint" && /* @__PURE__ */ jsxs18("button", { className: "bb-research-button", "aria-expanded": mapOpen, onClick: () => toggleMap(!mapOpen), children: [
          mapOpen ? "Close" : "Inspect",
          " decoder map"
        ] }),
        model.kind === "checkpoint" && /* @__PURE__ */ jsx18("button", { className: "bb-research-button", onClick: () => inspect(model.id), children: "View architecture" }),
        model.available && /* @__PURE__ */ jsx18("button", { className: "bb-research-button", onClick: () => configure(model.id), children: "Configure paired evaluation" })
      ] }),
      mapOpen && /* @__PURE__ */ jsxs18(Fragment13, { children: [
        /* @__PURE__ */ jsx18(Feedback, { error: map.error, loading: !map.data }),
        mapLayer && /* @__PURE__ */ jsxs18("div", { className: "bb-stack", children: [
          /* @__PURE__ */ jsxs18("label", { className: "bb-desk-field", children: [
            "Decoder layer",
            /* @__PURE__ */ jsx18("select", { value: mapIndex, onChange: (e) => pickMapLayer(Number(e.target.value)), children: map.data.layers.map((l, i) => /* @__PURE__ */ jsxs18("option", { value: i, children: [
              "Layer ",
              l.index,
              " \xB7 ",
              l.kind
            ] }, i)) })
          ] }),
          /* @__PURE__ */ jsxs18("details", { className: "bb-research-evidence", children: [
            /* @__PURE__ */ jsxs18("summary", { children: [
              mapLayer.tensors.length,
              " tensor headers"
            ] }),
            /* @__PURE__ */ jsx18("ul", { children: mapLayer.tensors.map((t) => /* @__PURE__ */ jsx18("li", { children: /* @__PURE__ */ jsx18("code", { children: t.name }) }, t.name)) })
          ] })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsx18("h3", { children: "Live native router" }),
    /* @__PURE__ */ jsx18(Feedback, { error: live.error, loading: !live.data }),
    live.data && /* @__PURE__ */ jsxs18("p", { children: [
      live.data.activity.backend,
      " \xB7 ",
      live.data.activity.status,
      ". ",
      live.data.activity.explanation,
      " ",
      live.data.activity.layers?.length ? live.data.activity.layers.length + " observed layers." : ""
    ] }),
    /* @__PURE__ */ jsx18("div", { children: /* @__PURE__ */ jsx18(StudioLink, { url: cap.data?.studio_url, anchor: "expert-activity", children: "Inspect native router in Studio" }) })
  ] });
}
function HarknessResearchTab({ enabled, discuss }) {
  const [tab, select] = useState18("Status");
  const [revision, refresh] = useState18(0);
  const [candidate, setCandidate] = useState18("");
  const [architecture, setArchitecture] = useState18("");
  return /* @__PURE__ */ jsxs18("div", { className: "bb-research bb-stack", children: [
    /* @__PURE__ */ jsx18("style", { children: RESEARCH_STYLES }),
    /* @__PURE__ */ jsxs18("section", { className: "bb-research-intro", children: [
      /* @__PURE__ */ jsxs18("div", { children: [
        /* @__PURE__ */ jsx18("h2", { children: "Harkness research" }),
        /* @__PURE__ */ jsx18("p", { className: "bb-muted", children: "Live runtime, checkpoint experiments and the evidence behind each research topic." })
      ] }),
      /* @__PURE__ */ jsx18("button", { className: "bb-research-button", onClick: () => refresh((value) => value + 1), children: "Refresh data" })
    ] }),
    /* @__PURE__ */ jsx18("nav", { className: "bb-section-nav", "aria-label": "Harkness research views", children: tabs.map((t) => /* @__PURE__ */ jsx18("button", { "aria-current": tab === t ? "page" : void 0, "aria-pressed": tab === t, onClick: () => select(t), children: t }, t)) }),
    tab === "Status" && /* @__PURE__ */ jsx18(Status, { revision }),
    tab === "Research knowledge" && /* @__PURE__ */ jsxs18(Fragment13, { children: [
      /* @__PURE__ */ jsx18(Knowledge, { revision, discuss }),
      /* @__PURE__ */ jsx18(Vault, { revision })
    ] }),
    tab === "Graph" && /* @__PURE__ */ jsx18(KnowledgeMap, { revision }),
    tab === "Architecture" && /* @__PURE__ */ jsx18(ArchitectureGallery, { revision, enabled, initialId: architecture }),
    tab === "Experts" && /* @__PURE__ */ jsx18(Experts, { revision, inspect: (id) => {
      setArchitecture(id);
      select("Architecture");
    }, configure: (id) => {
      setCandidate(id);
      select("Evaluations");
    } }),
    tab === "Evaluations" && /* @__PURE__ */ jsx18(PairedEvaluations, { revision, candidateId: candidate, enabled })
  ] });
}

// src/views/ResearchTab.tsx
import { useAppApi as useAppApi13 } from "@kirocrew/app-sdk";
import { Badge as Badge5, Btn as Btn6, Card as Card4, EmptyState as EmptyState4 } from "@kirocrew/app-sdk/ui";
import { useEffect as useEffect15, useRef as useRef15, useState as useState19 } from "react";
import { Fragment as Fragment14, jsx as jsx19, jsxs as jsxs19 } from "react/jsx-runtime";
var FILTERS = [
  { id: "all", label: "All statuses" },
  { id: "blocked", label: "Blocked" },
  { id: "measured", label: "Measured" },
  { id: "planned", label: "Planned" }
];
var STATUS_LABELS = { blocked: "Blocked", measured: "Measured", planned: "Planned" };
var RECEIPT_LABELS = {
  PASS: "Study passed its gate",
  QUARANTINED: "Quarantined",
  REJECTED_UNDERPOWERED: "Insufficient evidence",
  REJECTED_REGRESSION: "Rejected for regression"
};
function timestamp(value) {
  if (!value) return "";
  const time = new Date(value);
  return Number.isNaN(time.getTime()) ? "" : time.toLocaleString(void 0, { dateStyle: "medium", timeStyle: "short" });
}
function ResearchTab({ activeProject, onOpenLibrary, onOpenHarkness }) {
  const api = useAppApi13();
  const apiRef = useRef15(api);
  apiRef.current = api;
  const [loaded, setLoaded] = useState19(null);
  const [refresh, setRefresh] = useState19(0);
  const [error, setError] = useState19(null);
  const [tabScope, setTabScope] = useState19(activeProject ? "campaign" : "all");
  const [filter, setFilter] = useState19("all");
  const [chosen, setChosen] = useState19(null);
  const [document2, setDocument] = useState19(null);
  const [syncBusy, setSyncBusy] = useState19(false);
  const [syncMessage, setSyncMessage] = useState19(null);
  const syncRequest = useRef15(null);
  useEffect15(() => () => syncRequest.current?.abort(), []);
  const [notebookOverride, setNotebookOverride] = useState19(null);
  const documentRequest = useRef15(0);
  const project = activeProject || null;
  const data = loaded?.project === project ? loaded : null;
  const notebook = notebookOverride ?? data?.notebook;
  useEffect15(() => {
    let live = true;
    setError(null);
    setLoaded(null);
    setDocument(null);
    setChosen(null);
    ++documentRequest.current;
    const params = project ? `?${new URLSearchParams({ project })}` : "";
    apiRef.current.get(`${API}/research${params}`).then(
      (value) => {
        if (live) setLoaded(value);
      },
      () => {
        if (live) setError("The research catalog could not be loaded.");
      }
    );
    return () => {
      live = false;
    };
  }, [project, refresh]);
  const scoped = (data?.directions ?? []).filter((item) => tabScope === "all" || !project || item.scope === "related");
  const visible = scoped.filter((item) => filter === "all" || item.status === filter);
  const selected = visible.find((item) => item.id === chosen) ?? visible[0];
  const activeDocument = selected && document2?.id === selected.id ? document2 : null;
  const select = (id) => {
    setChosen(id);
    setDocument(null);
    ++documentRequest.current;
  };
  async function preview(direction, evidence) {
    if (!evidence.library) return;
    const request = ++documentRequest.current;
    setDocument({ id: direction.id, label: evidence.label });
    try {
      const params = new URLSearchParams({ source: evidence.library.source, rel_path: evidence.library.path });
      const result = await apiRef.current.get(`${API}/fusion/doc?${params}`);
      if (request === documentRequest.current) {
        setDocument({ id: direction.id, label: evidence.label, path: evidence.library.path, truncated: result.truncated, content: result.content ?? "", error: result.content == null ? "Preview unavailable." : void 0 });
      }
    } catch {
      if (request === documentRequest.current) setDocument({ id: direction.id, label: evidence.label, error: "The evidence file could not be opened." });
    }
  }
  async function syncDrive() {
    if (syncRequest.current) return;
    const request = new AbortController();
    syncRequest.current = request;
    setSyncBusy(true);
    setSyncMessage(null);
    try {
      const initial = await apiRef.current.post(`${API}/research/notebook/sync`, { background: true });
      const result = await awaitPipelineJob(apiRef.current, initial, request.signal);
      if (result.notebook) setNotebookOverride(result.notebook);
      setSyncMessage({ text: result.message ?? "Drive check completed.", error: false });
    } catch (error2) {
      if (!request.signal.aborted) setSyncMessage({ text: error2 instanceof Error ? error2.message : "Drive synchronization failed.", error: true });
    } finally {
      syncRequest.current = null;
      if (!request.signal.aborted) setSyncBusy(false);
    }
  }
  function discuss(direction) {
    const sources = direction.evidence.filter((item) => item.available).map((item) => `- ${item.workspace_path}`).join("\n");
    onOpenHarkness?.(`Help me plan the next experiment for ${direction.title}.

Research question: ${direction.question}
Observed blocker: ${direction.blocker}
Proposed next experiment: ${direction.next_step}${sources ? `

Local evidence paths:
${sources}` : ""}

Explain how you would verify the target result and the retention anchors.`);
  }
  return /* @__PURE__ */ jsxs19("div", { className: "bb-research bb-stack", children: [
    /* @__PURE__ */ jsx19("style", { children: RESEARCH_STYLES }),
    /* @__PURE__ */ jsxs19("section", { "aria-labelledby": "bb-research-heading", className: "bb-research-intro", children: [
      /* @__PURE__ */ jsxs19("div", { children: [
        /* @__PURE__ */ jsx19("h2", { id: "bb-research-heading", children: "Research directions" }),
        /* @__PURE__ */ jsx19("p", { className: "bb-muted", children: "Evidence, blockers, and the next experiment." })
      ] }),
      /* @__PURE__ */ jsxs19("div", { className: "bb-row", children: [
        data?.reviewed_on && /* @__PURE__ */ jsxs19("span", { className: "bb-muted", children: [
          "Reviewed ",
          /* @__PURE__ */ jsx19("time", { dateTime: data.reviewed_on, children: data.reviewed_on })
        ] }),
        /* @__PURE__ */ jsx19("button", { type: "button", className: "bb-research-button", disabled: !data && !error, onClick: () => {
          setNotebookOverride(null);
          setRefresh((value) => value + 1);
        }, children: "Refresh evidence" })
      ] })
    ] }),
    error ? /* @__PURE__ */ jsxs19(Card4, { children: [
      /* @__PURE__ */ jsx19("p", { role: "alert", children: error }),
      /* @__PURE__ */ jsx19(Btn6, { onClick: () => setRefresh((value) => value + 1), children: "Retry" })
    ] }) : !data ? /* @__PURE__ */ jsx19("p", { role: "status", className: "bb-muted", children: "Loading research directions\u2026" }) : data.status === "unavailable" ? /* @__PURE__ */ jsx19(EmptyState4, { title: "Research catalog unavailable", subtitle: "Open the local Library to inspect the documents available on this installation." }) : /* @__PURE__ */ jsxs19(Fragment14, { children: [
      /* @__PURE__ */ jsxs19("div", { className: "bb-research-controls", children: [
        project && /* @__PURE__ */ jsxs19("div", { className: "bb-section-nav", "aria-label": "Research scope", role: "group", children: [
          /* @__PURE__ */ jsx19("button", { type: "button", "aria-pressed": tabScope === "campaign", onClick: () => setTabScope("campaign"), children: "This campaign" }),
          /* @__PURE__ */ jsx19("button", { type: "button", "aria-pressed": tabScope === "all", onClick: () => setTabScope("all"), children: "All directions" })
        ] }),
        /* @__PURE__ */ jsx19("div", { className: "bb-section-nav", "aria-label": "Research status", role: "group", children: FILTERS.map((item) => /* @__PURE__ */ jsx19("button", { type: "button", "aria-pressed": filter === item.id, onClick: () => setFilter(item.id), children: item.label }, item.id)) })
      ] }),
      selected ? /* @__PURE__ */ jsxs19("div", { className: "bb-research-layout", children: [
        /* @__PURE__ */ jsx19("ul", { className: "bb-research-list", "aria-label": "Research directions", children: visible.map((direction) => /* @__PURE__ */ jsx19("li", { children: /* @__PURE__ */ jsxs19("button", { type: "button", className: "bb-research-item", "aria-pressed": direction.id === selected.id, onClick: () => select(direction.id), children: [
          /* @__PURE__ */ jsx19("strong", { children: direction.title }),
          /* @__PURE__ */ jsxs19("span", { className: "bb-muted", children: [
            direction.track,
            " \xB7 ",
            STATUS_LABELS[direction.status]
          ] })
        ] }) }, direction.id)) }),
        /* @__PURE__ */ jsxs19("article", { className: "bb-research-detail", "aria-labelledby": "bb-research-selected", children: [
          /* @__PURE__ */ jsxs19("div", { className: "bb-between", children: [
            /* @__PURE__ */ jsx19("h3", { id: "bb-research-selected", children: selected.title }),
            /* @__PURE__ */ jsx19(Badge5, { variant: selected.status === "blocked" ? "warn" : "muted", children: STATUS_LABELS[selected.status] })
          ] }),
          /* @__PURE__ */ jsx19("p", { className: "bb-muted", children: [selected.scope === "shared" ? "Cross-campaign" : selected.track + " research", selected.checkpoint].filter(Boolean).join(" \xB7 ") }),
          /* @__PURE__ */ jsx19("p", { children: selected.question }),
          selected.stages.length > 0 && /* @__PURE__ */ jsx19("dl", { className: "bb-research-phases bb-research-stages", children: selected.stages.map((stage) => /* @__PURE__ */ jsxs19("div", { children: [
            /* @__PURE__ */ jsx19("dt", { children: stage.label }),
            /* @__PURE__ */ jsx19("dd", { children: stage.value })
          ] }, stage.label)) }),
          /* @__PURE__ */ jsxs19("dl", { className: "bb-research-findings", children: [
            /* @__PURE__ */ jsxs19("div", { children: [
              /* @__PURE__ */ jsx19("dt", { children: "Achievement" }),
              /* @__PURE__ */ jsx19("dd", { children: selected.achievement })
            ] }),
            /* @__PURE__ */ jsxs19("div", { children: [
              /* @__PURE__ */ jsx19("dt", { children: "Blocker" }),
              /* @__PURE__ */ jsx19("dd", { children: selected.blocker })
            ] }),
            /* @__PURE__ */ jsxs19("div", { children: [
              /* @__PURE__ */ jsx19("dt", { children: "Next experiment" }),
              /* @__PURE__ */ jsx19("dd", { children: selected.next_step })
            ] })
          ] }),
          (selected.receipts.length > 0 || selected.evidence.length > 0) && /* @__PURE__ */ jsxs19("details", { className: "bb-research-evidence", children: [
            /* @__PURE__ */ jsx19("summary", { children: "Evidence and receipts" }),
            selected.evidence.length > 0 && /* @__PURE__ */ jsx19("ul", { className: "bb-research-evidence-list", children: selected.evidence.map((evidence) => /* @__PURE__ */ jsxs19("li", { children: [
              evidence.library ? /* @__PURE__ */ jsx19("button", { type: "button", className: "bb-link bb-research-evidence-link", onClick: () => void preview(selected, evidence), children: evidence.label }) : /* @__PURE__ */ jsx19("span", { children: evidence.label }),
              /* @__PURE__ */ jsxs19("small", { className: "bb-muted", children: [
                evidence.path,
                !evidence.available ? " \xB7 unavailable locally" : ""
              ] })
            ] }, evidence.path)) }),
            selected.receipts.map((receipt, index) => /* @__PURE__ */ jsxs19("p", { className: "bb-research-receipt bb-muted", children: [
              receipt.verdict ? RECEIPT_LABELS[receipt.verdict] ?? receipt.verdict : "Receipt verdict unavailable",
              typeof receipt.n_samples === "number" ? ` \xB7 ${receipt.n_samples} recorded samples` : "",
              receipt.git_sha ? ` \xB7 ${receipt.git_sha.slice(0, 10)}` : "",
              receipt.timestamp_utc ? ` \xB7 ${timestamp(receipt.timestamp_utc)}` : "",
              receipt.receipt_id && /* @__PURE__ */ jsxs19("small", { className: "bb-research-receipt-id", children: [
                "Receipt ",
                receipt.receipt_id
              ] })
            ] }, receipt.receipt_id ?? index))
          ] }, selected.id),
          activeDocument && /* @__PURE__ */ jsxs19("section", { className: "bb-research-document", "aria-label": activeDocument.label, children: [
            /* @__PURE__ */ jsxs19("div", { className: "bb-between", children: [
              /* @__PURE__ */ jsx19("strong", { children: activeDocument.label }),
              /* @__PURE__ */ jsx19("button", { className: "bb-research-button", type: "button", onClick: () => {
                setDocument(null);
                ++documentRequest.current;
              }, children: "Close evidence" })
            ] }),
            activeDocument.error ? /* @__PURE__ */ jsx19("p", { role: "alert", children: activeDocument.error }) : activeDocument.content === void 0 ? /* @__PURE__ */ jsx19("p", { role: "status", children: "Loading evidence\u2026" }) : /* @__PURE__ */ jsx19(MarkdownReader, { content: activeDocument.content, relPath: activeDocument.path, truncated: activeDocument.truncated })
          ] }),
          /* @__PURE__ */ jsxs19("div", { className: "bb-row", children: [
            onOpenHarkness && /* @__PURE__ */ jsx19(Btn6, { primary: true, onClick: () => discuss(selected), children: "Discuss in Harkness" }),
            onOpenLibrary && /* @__PURE__ */ jsx19(Btn6, { onClick: onOpenLibrary, children: "Open Library" })
          ] })
        ] })
      ] }) : /* @__PURE__ */ jsxs19(Card4, { children: [
        /* @__PURE__ */ jsx19(EmptyState4, { title: "No directions in this view", subtitle: "Choose another status or view the research portfolio." }),
        /* @__PURE__ */ jsx19(Btn6, { onClick: () => {
          setTabScope("all");
          setFilter("all");
        }, children: "Show all research" })
      ] })
    ] }),
    notebook && /* @__PURE__ */ jsxs19("section", { className: "bb-research-sync", "aria-labelledby": "bb-research-notebook", children: [
      /* @__PURE__ */ jsxs19("div", { className: "bb-between", children: [
        /* @__PURE__ */ jsxs19("div", { children: [
          /* @__PURE__ */ jsx19("h3", { id: "bb-research-notebook", children: notebook.name }),
          /* @__PURE__ */ jsx19("p", { className: "bb-muted", children: notebook.source_name })
        ] }),
        /* @__PURE__ */ jsxs19("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx19("button", { type: "button", className: "bb-research-button", disabled: syncBusy || !notebook.url || notebook.documentation !== "ready", onClick: () => void syncDrive(), children: syncBusy ? "Checking Drive\u2026" : "Sync Drive source" }),
          notebook.url && /* @__PURE__ */ jsx19("a", { className: "bb-research-button", href: notebook.url, target: "_blank", rel: "noopener noreferrer", children: "Open Notebook" })
        ] })
      ] }),
      /* @__PURE__ */ jsxs19("dl", { className: "bb-research-phases", children: [
        /* @__PURE__ */ jsxs19("div", { children: [
          /* @__PURE__ */ jsx19("dt", { children: "Local documentation" }),
          /* @__PURE__ */ jsx19("dd", { children: notebook.documentation === "ready" ? "Current revision" : notebook.documentation === "stale" ? "Document needs rendering" : "Document unavailable" })
        ] }),
        /* @__PURE__ */ jsxs19("div", { children: [
          /* @__PURE__ */ jsx19("dt", { children: "Google Drive" }),
          /* @__PURE__ */ jsx19("dd", { children: notebook.drive === "synced" ? "Current revision synchronized" : notebook.drive === "pending" ? "Sync pending" : "Drive configuration unavailable" }),
          timestamp(notebook.drive_updated_at) && /* @__PURE__ */ jsx19("small", { className: "bb-muted", children: timestamp(notebook.drive_updated_at) })
        ] }),
        /* @__PURE__ */ jsxs19("div", { children: [
          /* @__PURE__ */ jsx19("dt", { children: "NotebookLM" }),
          /* @__PURE__ */ jsx19("dd", { children: notebook.notebook === "verified" ? "Current revision verified" : notebook.notebook === "unverified" ? "Notebook revision unverified" : "Notebook unavailable" }),
          timestamp(notebook.notebook_verified_at) && /* @__PURE__ */ jsx19("small", { className: "bb-muted", children: timestamp(notebook.notebook_verified_at) })
        ] })
      ] }),
      syncMessage && /* @__PURE__ */ jsx19("p", { className: syncMessage.error ? "bb-warning" : "bb-muted", role: syncMessage.error ? "alert" : "status", children: syncMessage.text })
    ] })
  ] });
}

// src/views/StorageTab.tsx
import { useAppApi as useAppApi14 } from "@kirocrew/app-sdk";
import { Btn as Btn7, Card as Card5, CardTitle as CardTitle4, EmptyState as EmptyState5 } from "@kirocrew/app-sdk/ui";
import { useCallback as useCallback2, useEffect as useEffect16, useRef as useRef16, useState as useState20 } from "react";
import { Fragment as Fragment15, jsx as jsx20, jsxs as jsxs20 } from "react/jsx-runtime";
var BYTES_PER_GIB = 1024 ** 3;
function StorageTab() {
  const api = useAppApi14();
  const apiRef = useRef16(api);
  apiRef.current = api;
  const [fusion, setFusion] = useState20(null);
  const [harness, setHarness] = useState20(null);
  const [leaseMessage, setLeaseMessage] = useState20(null);
  const [unloadResult, setUnloadResult] = useState20(null);
  const [unloadError, setUnloadError] = useState20(null);
  const [breakdown, setBreakdown] = useState20(null);
  const [diag, setDiag] = useState20(null);
  const [dryRunResult, setDryRunResult] = useState20(null);
  const [busy, setBusy] = useState20(false);
  const [confirmAction, setConfirmAction] = useState20(null);
  const [error, setError] = useState20(null);
  const [driveBackups, setDriveBackups] = useState20();
  const [backupPath, setBackupPath] = useState20("");
  const [backupResult, setBackupResult] = useState20(null);
  const [backupError, setBackupError] = useState20("");
  const [backupBusy, setBackupBusy] = useState20(null);
  const [confirmRestore, setConfirmRestore] = useState20(false);
  const restoreButton = useRef16(null);
  const backupStatus = useRef16(null);
  const backupAlert = useRef16(null);
  const load = useCallback2(async () => {
    const client = apiRef.current;
    const [st2, dg, fs2, hs2] = await Promise.allSettled([
      client.get(`${API}/storage/breakdown`),
      client.get(`${API}/diagnostics`),
      client.get(`${API}/fusion/status`),
      client.get(`${API}/fusion/harness_storage`)
    ]);
    setBreakdown(st2.status === "fulfilled" ? st2.value : null);
    setDiag(dg.status === "fulfilled" ? dg.value : null);
    setFusion(fs2.status === "fulfilled" ? fs2.value : null);
    setHarness(hs2.status === "fulfilled" ? hs2.value : null);
  }, []);
  useEffect16(() => {
    void load();
  }, [load]);
  const restoring = backupResult?.state === "restoring";
  useEffect16(() => {
    if (!restoring) return;
    let active2 = true;
    let timer;
    async function check() {
      try {
        const status = await apiRef.current.get(`${API}/fusion/pipeline/restore-status?path=${encodeURIComponent(backupPath)}`);
        if (!active2) return;
        if (status.state === "restoring") {
          timer = window.setTimeout(check, 2500);
        } else {
          setBackupResult(status.state === "failed" ? null : status);
          if (status.state === "failed") setBackupError(status.message);
          else void load();
        }
      } catch (err) {
        if (!active2) return;
        setBackupResult(null);
        setBackupError(err instanceof Error ? err.message : String(err));
      }
    }
    timer = window.setTimeout(check, 2500);
    return () => {
      active2 = false;
      window.clearTimeout(timer);
    };
  }, [backupPath, load, restoring]);
  async function runPrune(dryRun) {
    setBusy(true);
    setError(null);
    try {
      const res = await api.post(`${API}/storage/prune`, { targets: ["caches", "tmp"], dry_run: dryRun });
      setDryRunResult(res);
      if (!dryRun) await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }
  async function releaseLease() {
    setConfirmAction(null);
    setBusy(true);
    setLeaseMessage(null);
    try {
      const res = await api.post(`${API}/fusion/lease/release`, { confirm_stale: true });
      setLeaseMessage(res.status);
      await load();
    } catch (err) {
      setLeaseMessage(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }
  async function unloadIdle() {
    setConfirmAction(null);
    setBusy(true);
    setUnloadResult(null);
    setUnloadError(null);
    try {
      const res = await api.post(`${API}/fusion/local_models/unload_idle`, { confirm_idle: true });
      setUnloadResult(res);
      await load();
    } catch (err) {
      setUnloadError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }
  async function loadDriveBackups() {
    try {
      setDriveBackups(await api.get(`${API}/fusion/pipeline/backups`));
    } catch {
      setDriveBackups(null);
    }
  }
  function startRestore() {
    setConfirmRestore(true);
    requestAnimationFrame(() => restoreButton.current?.focus());
  }
  async function handleBackup(restore) {
    setBackupBusy(restore ? "restore" : "inspect");
    setBackupError("");
    try {
      const result = await api.post(`${API}/fusion/pipeline/hydrate`, { tombstone_path: backupPath, restore });
      setBackupResult(result);
      if (restore) {
        setConfirmRestore(false);
        if (result.state !== "restoring") void load();
      }
      requestAnimationFrame(() => backupStatus.current?.focus());
    } catch (err) {
      setBackupError(err instanceof Error ? err.message : String(err));
      requestAnimationFrame(() => backupAlert.current?.focus());
    } finally {
      setBackupBusy(null);
    }
  }
  const detail = diag?.worker?.state === "online" ? diag.worker.detail : null;
  const active = typeof detail?.mlx_active_gb === "number" ? detail.mlx_active_gb : null;
  const residentBytes = fusion?.local_models?.status === "online" ? fusion.local_models.total_resident_bytes : null;
  const resident = typeof residentBytes === "number" ? residentBytes / BYTES_PER_GIB : null;
  const hostMemory = typeof diag?.host_memory_bytes === "number" && diag.host_memory_bytes > 0 ? diag.host_memory_bytes / BYTES_PER_GIB : null;
  const memoryReadings = [{ label: "MLX worker", value: active }, { label: "Local Models", value: resident }];
  const routes = fusion?.local_models?.resident_routes;
  const dirs = breakdown?.directories ?? [];
  const totalBytes = Number(breakdown?.total_bytes || 0) || 1;
  const canRestore = backupResult?.state === "metadata_ready" && backupResult.restore_available === true;
  return /* @__PURE__ */ jsxs20("div", { className: "bb-stack", children: [
    error && /* @__PURE__ */ jsx20(Card5, { children: /* @__PURE__ */ jsx20("div", { role: "alert", className: "bb-warning", children: error }) }),
    /* @__PURE__ */ jsxs20("section", { className: "bb-stack", "aria-labelledby": "bb-storage-maintenance", children: [
      /* @__PURE__ */ jsxs20("div", { children: [
        /* @__PURE__ */ jsx20("h2", { className: "bb-storage-heading", id: "bb-storage-maintenance", children: "Backups and cleanup" }),
        /* @__PURE__ */ jsx20("p", { className: "bb-muted bb-storage-scope", children: "Storage and maintenance are shared across campaigns." })
      ] }),
      /* @__PURE__ */ jsxs20("details", { className: "bb-overview-disclosure", onToggle: (event) => {
        if (event.currentTarget.open && driveBackups === void 0) void loadDriveBackups();
      }, children: [
        /* @__PURE__ */ jsxs20("summary", { children: [
          "Drive backups ",
          /* @__PURE__ */ jsx20("span", { children: "Inspect or restore offloaded artifacts" })
        ] }),
        /* @__PURE__ */ jsx20("div", { className: "bb-stack bb-disclosure-content", children: driveBackups === void 0 ? /* @__PURE__ */ jsx20("p", { role: "status", className: "bb-muted", children: "Looking for local backup records\u2026" }) : driveBackups === null ? /* @__PURE__ */ jsxs20("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx20("span", { children: "Backup records are unavailable." }),
          /* @__PURE__ */ jsx20(Btn7, { onClick: () => void loadDriveBackups(), children: "Retry" })
        ] }) : driveBackups.backups.length === 0 ? /* @__PURE__ */ jsx20("p", { className: "bb-muted", children: "No local Drive backup records found." }) : /* @__PURE__ */ jsxs20(Fragment15, { children: [
          /* @__PURE__ */ jsxs20("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs20("select", { className: "bb-select", "aria-label": "Backup to inspect", disabled: backupBusy !== null || restoring, value: backupPath, onChange: (event) => {
              setBackupPath(event.target.value);
              setBackupResult(null);
              setBackupError("");
              setConfirmRestore(false);
            }, children: [
              /* @__PURE__ */ jsx20("option", { value: "", disabled: true, children: "Choose a backup" }),
              driveBackups.backups.map((backup) => /* @__PURE__ */ jsx20("option", { value: backup.path, children: backup.name }, backup.path))
            ] }),
            /* @__PURE__ */ jsx20(Btn7, { disabled: backupBusy !== null || restoring || !backupPath, onClick: () => void handleBackup(false), children: backupBusy === "inspect" ? "Checking\u2026" : "Inspect record" })
          ] }),
          driveBackups.at_limit && /* @__PURE__ */ jsx20("p", { className: "bb-muted", children: "Showing up to 50 local backup records." }),
          backupResult && /* @__PURE__ */ jsxs20("div", { ref: backupStatus, tabIndex: -1, role: "status", className: "bb-storage-feedback", children: [
            /* @__PURE__ */ jsx20("strong", { children: backupResult.message }),
            typeof backupResult.metadata?.size_bytes === "number" && backupResult.metadata.size_bytes >= 0 && /* @__PURE__ */ jsx20("div", { children: fmtBytes(backupResult.metadata.size_bytes) }),
            backupResult.target && /* @__PURE__ */ jsx20("div", { className: "bb-mono bb-storage-path", title: backupResult.target, children: backupResult.target }),
            backupResult.restore_issue && /* @__PURE__ */ jsx20("p", { className: "bb-muted", children: backupResult.restore_issue })
          ] }),
          canRestore && (confirmRestore ? /* @__PURE__ */ jsxs20("div", { className: "bb-row", role: "group", "aria-label": "Confirm backup restoration", children: [
            /* @__PURE__ */ jsx20("button", { className: "bb-storage-primary", ref: restoreButton, disabled: backupBusy !== null, onClick: () => void handleBackup(true), children: backupBusy === "restore" ? "Restoring\u2026" : "Confirm restore" }),
            /* @__PURE__ */ jsx20(Btn7, { disabled: backupBusy !== null, onClick: () => {
              setConfirmRestore(false);
              requestAnimationFrame(() => backupStatus.current?.focus());
            }, children: "Cancel" }),
            /* @__PURE__ */ jsx20("span", { className: "bb-muted", children: "Drive bytes are checked before writing. A matching local file is verified in place. A different file at the destination blocks restoration." })
          ] }) : /* @__PURE__ */ jsx20("div", { children: /* @__PURE__ */ jsx20(Btn7, { primary: true, disabled: backupBusy !== null, onClick: startRestore, children: "Restore from Drive\u2026" }) })),
          backupError && /* @__PURE__ */ jsx20("p", { ref: backupAlert, tabIndex: -1, role: "alert", className: "bb-warning", children: backupError })
        ] }) })
      ] }),
      /* @__PURE__ */ jsxs20(Card5, { children: [
        /* @__PURE__ */ jsx20(CardTitle4, { children: "Clear caches and temporary files" }),
        /* @__PURE__ */ jsx20("div", { className: "bb-muted", style: { margin: "6px 0 12px" }, children: "Temporary folders with model artifacts or Drive backup records are kept." }),
        /* @__PURE__ */ jsxs20("div", { className: "bb-row", children: [
          /* @__PURE__ */ jsx20(Btn7, { disabled: busy, onClick: () => void runPrune(true), children: "Preview cleanup" }),
          /* @__PURE__ */ jsx20(
            Btn7,
            {
              primary: true,
              disabled: busy || !dryRunResult || dryRunResult.count === 0 || !dryRunResult.dry_run,
              onClick: () => void runPrune(false),
              children: "Clear caches and temp files"
            }
          )
        ] }),
        dryRunResult && /* @__PURE__ */ jsxs20("div", { className: "bb-mono", style: { marginTop: 10, fontSize: 12 }, children: [
          dryRunResult.dry_run ? "Preview: " : "Pruned: ",
          dryRunResult.dry_run ? `${dryRunResult.count} items (${fmtBytes(dryRunResult.reclaimable_bytes)})` : `${dryRunResult.removed_count ?? 0} of ${dryRunResult.count} items`,
          dryRunResult.protected?.length > 0 && /* @__PURE__ */ jsxs20("div", { children: [
            dryRunResult.protected.length,
            " protected paths kept."
          ] }),
          dryRunResult.errors?.length > 0 && /* @__PURE__ */ jsx20("div", { role: "alert", children: "Some paths could not be removed." })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs20("details", { className: "bb-overview-disclosure", children: [
      /* @__PURE__ */ jsxs20("summary", { children: [
        "Storage usage ",
        /* @__PURE__ */ jsx20("span", { children: "Research and Harkness files" })
      ] }),
      /* @__PURE__ */ jsxs20("div", { className: "bb-disclosure-content bb-grid-2", children: [
        /* @__PURE__ */ jsxs20(Card5, { children: [
          /* @__PURE__ */ jsxs20("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
            /* @__PURE__ */ jsxs20("div", { children: [
              /* @__PURE__ */ jsx20(CardTitle4, { children: "Research files" }),
              /* @__PURE__ */ jsxs20("div", { className: "bb-mono bb-muted", children: [
                "Total: ",
                fmtBytes(breakdown?.total_bytes)
              ] })
            ] }),
            /* @__PURE__ */ jsx20(Btn7, { onClick: () => void load(), children: "Refresh" })
          ] }),
          dirs.length === 0 ? /* @__PURE__ */ jsx20(EmptyState5, { title: "Storage breakdown unavailable" }) : /* @__PURE__ */ jsx20("div", { style: { display: "grid", gap: 8 }, children: dirs.map((d) => /* @__PURE__ */ jsxs20("div", { style: { display: "grid", gap: 4 }, children: [
            /* @__PURE__ */ jsxs20("div", { className: "bb-between", style: { fontSize: 12 }, children: [
              /* @__PURE__ */ jsxs20("span", { className: "bb-mono", children: [
                d.name,
                "/ ",
                d.is_symlink ? "(symlink)" : ""
              ] }),
              /* @__PURE__ */ jsx20("span", { className: "bb-mono", children: fmtBytes(d.size_bytes) })
            ] }),
            /* @__PURE__ */ jsx20("div", { className: "bb-bar-track", children: /* @__PURE__ */ jsx20(
              "div",
              {
                className: "bb-bar-fill",
                style: { width: `${Math.max(2, Number(d.size_bytes || 0) / totalBytes * 100)}%` }
              }
            ) })
          ] }, d.name)) })
        ] }),
        /* @__PURE__ */ jsxs20(Card5, { children: [
          /* @__PURE__ */ jsx20(CardTitle4, { children: "Harkness files" }),
          !harness ? /* @__PURE__ */ jsx20(EmptyState5, { title: "Harness storage unavailable" }) : /* @__PURE__ */ jsx20("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs20("table", { className: "bb-table", children: [
            /* @__PURE__ */ jsx20("thead", { children: /* @__PURE__ */ jsxs20("tr", { children: [
              /* @__PURE__ */ jsx20("th", { children: "Entry" }),
              /* @__PURE__ */ jsx20("th", { children: "Status" }),
              /* @__PURE__ */ jsx20("th", { children: "Entries" }),
              /* @__PURE__ */ jsx20("th", { children: "Size" })
            ] }) }),
            /* @__PURE__ */ jsx20("tbody", { children: harness.entries.map((entry) => /* @__PURE__ */ jsxs20("tr", { children: [
              /* @__PURE__ */ jsx20("td", { className: "bb-mono", children: entry.name }),
              /* @__PURE__ */ jsx20("td", { children: entry.status }),
              /* @__PURE__ */ jsx20("td", { children: entry.entry_count ?? "unknown" }),
              /* @__PURE__ */ jsx20("td", { children: fmtBytes(entry.size_bytes) })
            ] }, entry.name)) })
          ] }) })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs20("details", { className: "bb-overview-disclosure", children: [
      /* @__PURE__ */ jsxs20("summary", { children: [
        "System diagnostics ",
        /* @__PURE__ */ jsx20("span", { children: "Memory, models, and Metal lease" })
      ] }),
      /* @__PURE__ */ jsxs20("div", { className: "bb-disclosure-content bb-stack", children: [
        /* @__PURE__ */ jsxs20("div", { className: "bb-grid-2", children: [
          /* @__PURE__ */ jsxs20(Card5, { children: [
            /* @__PURE__ */ jsx20(CardTitle4, { children: "Unified memory" }),
            /* @__PURE__ */ jsxs20("p", { className: "bb-muted bb-storage-scope", children: [
              "Host capacity ",
              hostMemory == null ? "unavailable" : `${fmtNum(hostMemory, 1)} GiB`,
              ". Readings cover the listed services."
            ] }),
            memoryReadings.map(({ label: label2, value }) => /* @__PURE__ */ jsxs20("div", { className: "bb-memory-reading", children: [
              /* @__PURE__ */ jsxs20("div", { className: "bb-between", children: [
                /* @__PURE__ */ jsx20("span", { children: label2 }),
                /* @__PURE__ */ jsx20("strong", { children: value == null ? "Unavailable" : `${fmtNum(value, 2)} GiB` })
              ] }),
              hostMemory != null && value != null && /* @__PURE__ */ jsx20("div", { className: "bb-memory", "aria-hidden": "true", children: /* @__PURE__ */ jsx20("div", { className: "bb-memory-fill", style: { width: `${Math.min(100, Math.max(0, value / hostMemory * 100))}%` } }) })
            ] }, label2)),
            /* @__PURE__ */ jsxs20("div", { className: "bb-mono bb-muted", children: [
              "Worker PID ",
              diag?.worker?.pid ?? "unknown",
              " \xB7 Cache ",
              fmtNum(detail?.mlx_cache_gb, 2),
              " GiB \xB7 Peak ",
              fmtNum(detail?.mlx_peak_gb, 2),
              " GiB \xB7 RSS ",
              fmtNum(detail?.process_rss_mb, 1),
              " MiB"
            ] }),
            /* @__PURE__ */ jsxs20("div", { style: { marginTop: 12 }, children: [
              /* @__PURE__ */ jsx20("strong", { children: "Loaded models" }),
              routes == null ? /* @__PURE__ */ jsx20("div", { className: "bb-muted", children: "unknown" }) : routes.length === 0 ? /* @__PURE__ */ jsx20("div", { className: "bb-muted", children: "No models loaded" }) : /* @__PURE__ */ jsx20("div", { className: "bb-table-wrap", children: /* @__PURE__ */ jsxs20("table", { className: "bb-table", children: [
                /* @__PURE__ */ jsx20("thead", { children: /* @__PURE__ */ jsxs20("tr", { children: [
                  /* @__PURE__ */ jsx20("th", { children: "Route" }),
                  /* @__PURE__ */ jsx20("th", { children: "Size" }),
                  /* @__PURE__ */ jsx20("th", { children: "Active requests" })
                ] }) }),
                /* @__PURE__ */ jsx20("tbody", { children: routes.map((route3) => /* @__PURE__ */ jsxs20("tr", { children: [
                  /* @__PURE__ */ jsx20("td", { className: "bb-mono", children: route3.id }),
                  /* @__PURE__ */ jsx20("td", { children: route3.size_gb == null ? "unknown" : `${fmtNum(route3.size_gb, 2)} GB` }),
                  /* @__PURE__ */ jsx20("td", { children: route3.active_requests ?? "unknown" })
                ] }, route3.id)) })
              ] }) })
            ] }),
            /* @__PURE__ */ jsxs20("div", { className: "bb-row", style: { marginTop: 12 }, children: [
              /* @__PURE__ */ jsx20("a", { className: "bb-link", href: "/apps/local-models", children: "Open Local Models \u2197" }),
              confirmAction === "unload" ? /* @__PURE__ */ jsxs20(Fragment15, { children: [
                /* @__PURE__ */ jsx20(Btn7, { primary: true, disabled: busy, onClick: () => void unloadIdle(), children: "Confirm Unload" }),
                /* @__PURE__ */ jsx20(Btn7, { disabled: busy, onClick: () => setConfirmAction(null), children: "Cancel" })
              ] }) : /* @__PURE__ */ jsx20(Btn7, { disabled: busy, onClick: () => setConfirmAction("unload"), children: "Unload idle models\u2026" })
            ] }),
            unloadResult && /* @__PURE__ */ jsxs20("div", { role: "status", className: "bb-muted", style: { marginTop: 10 }, children: [
              unloadResult.ok ? "Unload request completed." : "Unload request reported errors.",
              " Unloaded: ",
              unloadResult.unloaded.length ? unloadResult.unloaded.join(", ") : "none",
              " \xB7 Skipped busy: ",
              unloadResult.skipped_busy.length ? unloadResult.skipped_busy.join(", ") : "none",
              unloadResult.errors.length > 0 && /* @__PURE__ */ jsxs20(Fragment15, { children: [
                " \xB7 Errors: ",
                JSON.stringify(unloadResult.errors)
              ] })
            ] }),
            unloadError && /* @__PURE__ */ jsx20("div", { role: "alert", className: "bb-warning", style: { marginTop: 10 }, children: unloadError })
          ] }),
          /* @__PURE__ */ jsxs20(Card5, { children: [
            /* @__PURE__ */ jsxs20("div", { className: "bb-between", children: [
              /* @__PURE__ */ jsx20(CardTitle4, { children: "Metal lease" }),
              confirmAction === "lease" ? /* @__PURE__ */ jsxs20("div", { className: "bb-row", children: [
                /* @__PURE__ */ jsx20(Btn7, { primary: true, disabled: busy, onClick: () => void releaseLease(), children: "Confirm Release" }),
                /* @__PURE__ */ jsx20(Btn7, { disabled: busy, onClick: () => setConfirmAction(null), children: "Cancel" })
              ] }) : /* @__PURE__ */ jsx20(Btn7, { disabled: busy || !fusion?.metal_lease, onClick: () => setConfirmAction("lease"), children: "Release stale lease\u2026" })
            ] }),
            /* @__PURE__ */ jsx20("div", { className: "bb-muted", children: "The gateway verifies staleness before release." }),
            /* @__PURE__ */ jsx20("pre", { className: "bb-pre", children: fusion === null ? "unknown" : fusion.metal_lease ? JSON.stringify(fusion.metal_lease, null, 2) : "idle (no active lease)" }),
            leaseMessage && /* @__PURE__ */ jsx20("div", { role: "status", className: "bb-muted", children: leaseMessage })
          ] })
        ] }),
        /* @__PURE__ */ jsxs20(Card5, { children: [
          /* @__PURE__ */ jsx20(CardTitle4, { children: "Runtime diagnostics" }),
          !diag ? /* @__PURE__ */ jsx20(EmptyState5, { title: "Diagnostics unavailable" }) : /* @__PURE__ */ jsxs20("div", { style: { display: "grid", gap: 6, marginTop: 8, fontSize: 12 }, children: [
            /* @__PURE__ */ jsxs20("div", { children: [
              /* @__PURE__ */ jsx20("strong", { children: "Engine root:" }),
              " ",
              /* @__PURE__ */ jsx20("span", { className: "bb-mono", children: diag.engine_root }),
              " (",
              diag.engine_root_exists ? "ok" : "missing",
              ")"
            ] }),
            /* @__PURE__ */ jsxs20("div", { children: [
              /* @__PURE__ */ jsx20("strong", { children: "MLX Python:" }),
              " ",
              /* @__PURE__ */ jsx20("span", { className: "bb-mono", children: diag.mlx_python || "unknown" }),
              " (",
              diag.mlx_python_exists ? "ok" : "missing",
              ")"
            ] }),
            /* @__PURE__ */ jsxs20("div", { children: [
              /* @__PURE__ */ jsx20("strong", { children: "Worker target:" }),
              " ",
              /* @__PURE__ */ jsxs20("span", { className: "bb-mono", children: [
                diag.worker_host,
                ":",
                diag.worker_port
              ] }),
              " (",
              diag.worker?.state || "unknown",
              diag.worker?.pid ? ` \xB7 PID ${diag.worker.pid}` : "",
              ")"
            ] }),
            diag.worker?.state === "online" && diag.worker?.detail && /* @__PURE__ */ jsxs20("div", { className: "bb-mono bb-muted", children: [
              "MLX Active: ",
              diag.worker.detail.mlx_active_gb ?? "unknown",
              " GB \xB7 Cache: ",
              diag.worker.detail.mlx_cache_gb ?? "unknown",
              " GB \xB7 Peak: ",
              diag.worker.detail.mlx_peak_gb ?? "unknown",
              " GB \xB7 RSS: ",
              diag.worker.detail.process_rss_mb ?? "unknown",
              " MB"
            ] }),
            /* @__PURE__ */ jsxs20("div", { children: [
              /* @__PURE__ */ jsx20("strong", { children: "Config source:" }),
              " ",
              /* @__PURE__ */ jsx20("span", { className: "bb-mono", children: diag.config_source })
            ] }),
            /* @__PURE__ */ jsx20("div", { className: "bb-muted", children: "Precedence: env vars > data/config.json > ~/.config/bender-bench/config.json > bundled ./engine" })
          ] })
        ] })
      ] })
    ] })
  ] });
}

// src/views/WeightLabTab.tsx
import { useAppApi as useAppApi15 } from "@kirocrew/app-sdk";
import { Badge as Badge7, Btn as Btn8, Card as Card6, CardTitle as CardTitle5, EmptyState as EmptyState6 } from "@kirocrew/app-sdk/ui";
import { useEffect as useEffect17, useRef as useRef17, useState as useState21 } from "react";
import { jsx as jsx21, jsxs as jsxs21 } from "react/jsx-runtime";
var COHORT_HINTS = {
  pure_svd: "Builds a tapered, clipped update from the selected singular directions.",
  pure_dual: "Builds a Procrustes-style rotation from the selected singular directions.",
  pure_graft: "Tests a graft-style update in this tensor\u2019s singular basis.",
  hybrid: "Tests a tapered update with optional projection away from protected directions."
};
function WeightLabTab({ activeProject, workerOnline, onOpenStorage }) {
  const api = useAppApi15();
  const apiRef = useRef17(api);
  apiRef.current = api;
  const [models, setModels] = useState21([]);
  const [project, setProject] = useState21("");
  const [scope, setScope] = useState21("campaign");
  const [revision, setRevision] = useState21(0);
  const [cohort, setCohort] = useState21("pure_svd");
  const [layer, setLayer] = useState21(7);
  const [moduleName, setModuleName] = useState21("mlp.down_proj");
  const [alpha, setAlpha] = useState21(5e-4);
  const [rank, setRank] = useState21(16);
  const [nullspace, setNullspace] = useState21(true);
  const [storageMode, setStorageMode] = useState21("bf16_residual");
  const [busyOp, setBusyOp] = useState21(null);
  const busy = busyOp !== null;
  const [preflight, setPreflight] = useState21(null);
  const [result, setResult] = useState21(null);
  const [error, setError] = useState21(null);
  const [loading, setLoading] = useState21(true);
  useEffect17(() => {
    let current = true;
    setLoading(true);
    const query = scope === "campaign" ? `?project=${encodeURIComponent(activeProject)}` : "";
    void apiRef.current.get(`${API}/models${query}`).then((result2) => {
      if (!current) return;
      setModels(result2.models);
      setProject((value) => result2.models.some((model) => model.resolved_path === value) ? value : result2.models.find((model) => model.weights_status === "weights_ready")?.resolved_path ?? result2.models[0]?.resolved_path ?? "");
      setError(null);
      setLoading(false);
    }, (err) => {
      if (current) {
        setError(err instanceof Error ? err.message : String(err));
        setLoading(false);
      }
    });
    return () => {
      current = false;
    };
  }, [scope, revision, activeProject]);
  const selected = models.find((model) => model.resolved_path === project);
  const weightsReady = selected?.weights_status === "weights_ready";
  const maxLayer = selected?.num_hidden_layers == null ? void 0 : Math.max(0, Number(selected.num_hidden_layers) - 1);
  const validLayer = Number.isInteger(layer) && layer >= 0 && (maxLayer === void 0 || layer <= maxLayer);
  function changeScope(next) {
    if (scope === next) return;
    setScope(next);
    setModels([]);
    setProject("");
    setPreflight(null);
    setResult(null);
    setError(null);
  }
  async function runPreflight() {
    if (!selected || !weightsReady) return;
    setBusyOp("preflight");
    setError(null);
    setPreflight(null);
    try {
      setPreflight(await api.post(`${API}/preflight/safetensors`, { model_id: selected.id, model_path: selected.resolved_path }));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusyOp(null);
    }
  }
  async function executeKernel() {
    if (!selected || !weightsReady || !preflight?.ok || !validLayer) return;
    setBusyOp("kernel");
    setError(null);
    try {
      const res = await api.post(`${API}/mlx/spectrum`, {
        project: selected.id,
        project_id: scope === "campaign" ? activeProject : void 0,
        model_path: selected.resolved_path,
        cohort,
        layer,
        module: moduleName,
        alpha,
        rank,
        nullspace,
        storage_mode: storageMode
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setResult(null);
    } finally {
      setBusyOp(null);
    }
  }
  const headroom = preflight?.headroom_gb;
  const estimate = preflight?.estimated_metal_gb ?? selected?.estimated_metal_gb;
  const sv = result?.top_singular_values ?? [];
  const maxSv = Math.max(...sv, 1e-6);
  return /* @__PURE__ */ jsxs21("div", { className: "bb-stack", children: [
    /* @__PURE__ */ jsxs21("div", { className: "bb-section-nav", role: "group", "aria-label": "Weight Lab scope", children: [
      /* @__PURE__ */ jsx21("button", { type: "button", "aria-pressed": scope === "campaign", disabled: busy, onClick: () => changeScope("campaign"), children: "Campaign models" }),
      /* @__PURE__ */ jsx21("button", { type: "button", "aria-pressed": scope === "shared", disabled: busy, onClick: () => changeScope("shared"), children: "Shared inventory" })
    ] }),
    /* @__PURE__ */ jsxs21("div", { className: "bb-split", children: [
      /* @__PURE__ */ jsxs21(Card6, { children: [
        /* @__PURE__ */ jsx21(CardTitle5, { children: "Tensor experiment" }),
        /* @__PURE__ */ jsx21("div", { className: "bb-muted", style: { marginBottom: 12 }, children: "Measures a selected tensor on Apple Silicon Metal." }),
        /* @__PURE__ */ jsxs21("div", { style: { display: "grid", gap: 10 }, children: [
          /* @__PURE__ */ jsxs21("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Checkpoint",
            /* @__PURE__ */ jsxs21("select", { className: "bb-select", value: project, disabled: busy, onChange: (e) => {
              setProject(e.target.value);
              setPreflight(null);
              setResult(null);
              setError(null);
            }, children: [
              /* @__PURE__ */ jsx21("option", { value: "", children: scope === "campaign" ? "Choose a campaign checkpoint" : "Choose a shared checkpoint" }),
              models.map((m) => /* @__PURE__ */ jsxs21("option", { value: m.resolved_path, children: [
                m.id,
                " \xB7 ",
                m.source,
                " \xB7 ",
                m.weights_status
              ] }, m.resolved_path))
            ] })
          ] }),
          !weightsReady && /* @__PURE__ */ jsx21("p", { className: "bb-muted", role: "status", children: loading ? "Checking local model inventory\u2026" : selected ? "This model entry is missing weight shards." : scope === "campaign" ? "No checkpoint selected for this campaign. Link local weights or choose the shared inventory." : "Choose a local model with verified weight shards." }),
          /* @__PURE__ */ jsxs21("div", { className: "bb-notice", children: [
            "Estimated Metal: ",
            fmtNum(estimate, 2),
            " GB \xB7 Headroom: ",
            fmtNum(headroom, 2),
            " GB ",
            /* @__PURE__ */ jsx21("span", { className: "bb-muted", children: "(serialized weights baseline; excludes runtime overhead)" }),
            estimate != null && headroom != null && estimate > headroom && /* @__PURE__ */ jsx21("div", { className: "bb-warning", children: "Estimated footprint exceeds reported headroom." })
          ] }),
          /* @__PURE__ */ jsx21(Btn8, { disabled: busy || !workerOnline || !weightsReady, onClick: () => void runPreflight(), children: "Preflight Check" }),
          preflight && /* @__PURE__ */ jsxs21("div", { className: "bb-notice", children: [
            /* @__PURE__ */ jsxs21("div", { className: "bb-between", children: [
              /* @__PURE__ */ jsxs21(Badge7, { variant: preflight.ok ? "ok" : "warn", children: [
                "Preflight \xB7 ",
                preflight.status ?? "unknown"
              ] }),
              !preflight.ok && onOpenStorage && /* @__PURE__ */ jsx21(Btn8, { onClick: onOpenStorage, children: "Open Storage & Health" })
            ] }),
            !preflight.ok && /* @__PURE__ */ jsx21("p", { className: "bb-muted", children: "Inspect the model shards and memory headroom before running a kernel." }),
            /* @__PURE__ */ jsx21("pre", { className: "bb-pre", children: JSON.stringify(preflight, null, 2) })
          ] }),
          /* @__PURE__ */ jsxs21("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Operator Cohort",
            /* @__PURE__ */ jsxs21("select", { className: "bb-select", value: cohort, onChange: (e) => setCohort(e.target.value), children: [
              /* @__PURE__ */ jsx21("option", { value: "pure_svd", children: "SVD windowing" }),
              /* @__PURE__ */ jsx21("option", { value: "pure_dual", children: "Procrustes-style alignment" }),
              /* @__PURE__ */ jsx21("option", { value: "pure_graft", children: "Graft-style update" }),
              /* @__PURE__ */ jsx21("option", { value: "hybrid", children: "Hybrid nullspace" })
            ] }),
            /* @__PURE__ */ jsx21("span", { className: "bb-muted", children: COHORT_HINTS[cohort] })
          ] }),
          /* @__PURE__ */ jsxs21("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs21("label", { style: { display: "grid", gap: 4, fontSize: 12, flex: 1 }, children: [
              "Layer",
              /* @__PURE__ */ jsx21(
                "input",
                {
                  className: "bb-input bb-mono",
                  type: "number",
                  min: 0,
                  max: maxLayer,
                  value: layer,
                  onChange: (e) => setLayer(Number(e.target.value) || 0)
                }
              )
            ] }),
            /* @__PURE__ */ jsxs21("label", { style: { display: "grid", gap: 4, fontSize: 12, flex: 1 }, children: [
              "Rank k",
              /* @__PURE__ */ jsx21(
                "input",
                {
                  className: "bb-input bb-mono",
                  type: "number",
                  min: 1,
                  max: 64,
                  value: rank,
                  onChange: (e) => setRank(Number(e.target.value) || 1)
                }
              )
            ] })
          ] }),
          /* @__PURE__ */ jsxs21("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Module",
            /* @__PURE__ */ jsxs21("select", { className: "bb-select", value: moduleName, onChange: (e) => setModuleName(e.target.value), children: [
              /* @__PURE__ */ jsx21("option", { value: "mlp.down_proj", children: "mlp.down_proj" }),
              /* @__PURE__ */ jsx21("option", { value: "self_attn.o_proj", children: "self_attn.o_proj" }),
              /* @__PURE__ */ jsx21("option", { value: "mixer.shared_experts.down_proj", children: "mixer.shared_experts.down_proj" }),
              /* @__PURE__ */ jsx21("option", { value: "mixer.o_proj", children: "mixer.o_proj" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs21("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Alpha (",
            alpha,
            ")",
            /* @__PURE__ */ jsx21(
              "input",
              {
                type: "range",
                min: 1e-4,
                max: 0.01,
                step: 1e-4,
                value: alpha,
                onChange: (e) => setAlpha(Number(e.target.value))
              }
            ),
            /* @__PURE__ */ jsxs21("div", { className: "bb-row", children: [
              /* @__PURE__ */ jsx21(Btn8, { onClick: () => setAlpha(5e-4), children: "0.0005 Conservative" }),
              /* @__PURE__ */ jsx21(Btn8, { onClick: () => setAlpha(2e-3), children: "0.002 Balanced" }),
              /* @__PURE__ */ jsx21(Btn8, { onClick: () => setAlpha(8e-3), children: "0.008 Aggressive" })
            ] })
          ] }),
          /* @__PURE__ */ jsxs21("label", { className: "bb-row", style: { fontSize: 12 }, children: [
            /* @__PURE__ */ jsx21("input", { type: "checkbox", checked: nullspace, onChange: (e) => setNullspace(e.target.checked) }),
            "Orthogonal Nullspace Projection"
          ] }),
          /* @__PURE__ */ jsxs21("label", { style: { display: "grid", gap: 4, fontSize: 12 }, children: [
            "Storage Mode",
            /* @__PURE__ */ jsxs21("select", { className: "bb-select", value: storageMode, onChange: (e) => setStorageMode(e.target.value), children: [
              /* @__PURE__ */ jsx21("option", { value: "bf16_residual", children: "BF16 Residual Adapter (Recommended)" }),
              /* @__PURE__ */ jsx21("option", { value: "bf16_lowrank_residual", children: "BF16 Low-Rank Residual (Compact)" }),
              /* @__PURE__ */ jsx21("option", { value: "baked_bf16", children: "Baked BF16" }),
              /* @__PURE__ */ jsx21("option", { value: "requant_4bit", children: "4-Bit Requantized" })
            ] })
          ] }),
          /* @__PURE__ */ jsx21(Btn8, { primary: true, disabled: busy || !workerOnline || !weightsReady || !preflight?.ok || !validLayer, onClick: () => void executeKernel(), children: busyOp === "kernel" ? "Computing SVD\u2026" : workerOnline ? "Execute Physical MLX Kernel" : "Start MLX Worker in Overview" })
        ] })
      ] }),
      /* @__PURE__ */ jsxs21(Card6, { children: [
        /* @__PURE__ */ jsx21(CardTitle5, { children: "Singular Spectrum & Tensor Readout" }),
        error && /* @__PURE__ */ jsxs21(
          "div",
          {
            style: {
              marginTop: 10,
              padding: 12,
              borderRadius: 10,
              background: "var(--warn-subtle)",
              border: "1px solid var(--bb-warn)",
              display: "grid",
              gap: 8
            },
            children: [
              /* @__PURE__ */ jsxs21("div", { className: "bb-between", children: [
                /* @__PURE__ */ jsx21(Badge7, { variant: "warn", children: error.includes("409") || error.includes("kernel_busy") ? "409 \xB7 Resource busy" : error.includes("422") || error.includes("weights_unavailable") || error.includes("non_finite") ? "422 \xB7 Preflight or weights" : "Request error" }),
                onOpenStorage && /* @__PURE__ */ jsx21(Btn8, { onClick: onOpenStorage, children: "Open Storage & Health" })
              ] }),
              /* @__PURE__ */ jsx21("div", { className: "bb-mono", style: { fontSize: 12 }, children: error }),
              /* @__PURE__ */ jsx21("div", { className: "bb-muted", children: "Check model shards and available memory; if a lease is blocking work, inspect its holder in Storage & Health." })
            ]
          }
        ),
        !result && !error && /* @__PURE__ */ jsx21(
          EmptyState6,
          {
            title: workerOnline ? "No tensor result yet" : "MLX worker offline",
            subtitle: workerOnline ? "Select a checkpoint and finish preflight to run an experiment." : "Start the MLX Worker from Overview to slice tensors on Metal."
          }
        ),
        result && /* @__PURE__ */ jsxs21("div", { style: { display: "grid", gap: 12, marginTop: 10 }, children: [
          /* @__PURE__ */ jsxs21("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs21(Badge7, { variant: "ok", children: [
              fmtNum(result.latency_ms, 2),
              " ms"
            ] }),
            /* @__PURE__ */ jsxs21(Badge7, { variant: "muted", children: [
              "Shape [",
              (result.tensor_shape || []).join(" \xD7 "),
              "]"
            ] }),
            /* @__PURE__ */ jsxs21(Badge7, { variant: "muted", children: [
              "\u2016\u0394W\u2016_F ",
              fmtNum(result.frobenius_norm, 6)
            ] }),
            /* @__PURE__ */ jsxs21(Badge7, { variant: "muted", children: [
              "Retained ",
              fmtNum(result.retained_energy_pct, 2),
              "%"
            ] }),
            /* @__PURE__ */ jsxs21(Badge7, { variant: "muted", children: [
              "BF16 drift ",
              result.bf16_drift_pct == null ? "unknown" : `${fmtNum(result.bf16_drift_pct, 6)}%`
            ] }),
            /* @__PURE__ */ jsxs21(Badge7, { variant: "muted", children: [
              "Adapter overhead ",
              result.adapter_overhead_kb == null ? "unknown" : `${fmtNum(result.adapter_overhead_kb, 2)} KB`
            ] }),
            /* @__PURE__ */ jsxs21(Badge7, { variant: "muted", children: [
              "Compression ratio ",
              result.compression_ratio == null ? "unknown" : fmtNum(result.compression_ratio, 2)
            ] }),
            /* @__PURE__ */ jsxs21(Badge7, { variant: "muted", children: [
              "Signal survival cosine ",
              fmtNum(result.signal_survival_cos, 6)
            ] }),
            /* @__PURE__ */ jsxs21(Badge7, { variant: "muted", children: [
              "Predicted anchor drift ",
              fmtNum(result.predicted_anchor_drift_pct, 6),
              "%"
            ] }),
            result.rank_preserved != null && /* @__PURE__ */ jsxs21(
              "span",
              {
                className: "bb-mono",
                style: {
                  fontSize: 11,
                  padding: "2px 8px",
                  borderRadius: 999,
                  border: "1px solid var(--bb-info)",
                  color: "var(--bb-info)"
                },
                children: [
                  "Nullspace cutoff k_r=",
                  result.rank_preserved
                ]
              }
            )
          ] }),
          /* @__PURE__ */ jsx21("div", { style: { display: "grid", gap: 6 }, children: sv.map((val, idx) => /* @__PURE__ */ jsxs21("div", { className: "bb-row", style: { gap: 10 }, children: [
            /* @__PURE__ */ jsxs21("span", { className: "bb-mono", style: { width: 34, fontSize: 11.5 }, children: [
              "\u03C3",
              idx + 1
            ] }),
            /* @__PURE__ */ jsx21("div", { className: "bb-bar-track", style: { flex: 1 }, children: /* @__PURE__ */ jsx21("div", { className: "bb-bar-fill", style: { width: `${Math.max(4, val / maxSv * 100)}%` } }) }),
            /* @__PURE__ */ jsx21("span", { className: "bb-mono", style: { width: 72, textAlign: "right", fontSize: 11.5 }, children: val.toFixed(2) })
          ] }, idx)) }),
          /* @__PURE__ */ jsx21("pre", { className: "bb-pre", children: JSON.stringify(result, null, 2) })
        ] })
      ] })
    ] }),
    /* @__PURE__ */ jsxs21("details", { className: "bb-overview-disclosure", children: [
      /* @__PURE__ */ jsxs21("summary", { children: [
        "Model inventory ",
        /* @__PURE__ */ jsxs21("span", { children: [
          models.length,
          " found"
        ] })
      ] }),
      /* @__PURE__ */ jsx21("div", { className: "bb-disclosure-content", children: /* @__PURE__ */ jsxs21(Card6, { children: [
        /* @__PURE__ */ jsxs21("div", { className: "bb-between", style: { marginBottom: 10 }, children: [
          /* @__PURE__ */ jsxs21(CardTitle5, { children: [
            scope === "campaign" ? "Campaign model inventory" : "Shared model inventory",
            " (",
            models.length,
            ")"
          ] }),
          /* @__PURE__ */ jsx21(Btn8, { onClick: () => setRevision((value) => value + 1), children: "Refresh" })
        ] }),
        models.length === 0 ? /* @__PURE__ */ jsx21(EmptyState6, { title: "No local model directories found" }) : /* @__PURE__ */ jsx21("div", { className: "bb-grid-2", children: models.map((m) => /* @__PURE__ */ jsxs21(
          "div",
          {
            style: {
              border: "1px solid var(--bb-border)",
              borderRadius: 10,
              padding: 12,
              display: "grid",
              gap: 6,
              minWidth: 0,
              maxWidth: "100%"
            },
            children: [
              /* @__PURE__ */ jsxs21("div", { className: "bb-between", children: [
                /* @__PURE__ */ jsx21("strong", { className: "bb-path", children: m.id }),
                /* @__PURE__ */ jsxs21("div", { className: "bb-row", children: [
                  /* @__PURE__ */ jsx21(Badge7, { variant: "muted", children: m.architecture ?? "unknown" }),
                  /* @__PURE__ */ jsx21(Badge7, { variant: "muted", children: m.quantized == null ? "quantization unknown" : m.quantized ? "quantized" : "unquantized" }),
                  /* @__PURE__ */ jsx21(Badge7, { variant: m.weights_status === "weights_ready" ? "ok" : "warn", children: m.weights_status })
                ] })
              ] }),
              /* @__PURE__ */ jsxs21("div", { className: "bb-mono bb-muted bb-path", children: [
                m.source,
                " \xB7 ",
                m.model_type,
                " \xB7 estimated Metal ",
                fmtNum(m.estimated_metal_gb, 2),
                " GB \xB7 ",
                m.num_hidden_layers ?? "?",
                "L \xB7 dim ",
                m.hidden_size ?? "?",
                " \xB7 ",
                fmtBytes(m.size_bytes)
              ] }),
              /* @__PURE__ */ jsx21("div", { className: "bb-mono bb-muted bb-path", children: m.resolved_path })
            ]
          },
          m.resolved_path
        )) })
      ] }) })
    ] })
  ] });
}

// src/App.tsx
import { jsx as jsx22, jsxs as jsxs22 } from "react/jsx-runtime";
var SECTIONS = [
  { label: "Workspace", icon: LayoutDashboard, views: ["overview", "research", "harkness"] },
  { label: "Experiments", icon: FlaskConical, views: ["benchmarks", "weightlab"] },
  { label: "Library", icon: BookOpen, views: ["library"] },
  { label: "Storage", icon: HardDrive, views: ["storage"] }
];
var VIEW_LABELS = {
  overview: "Overview",
  research: "Research directions",
  harkness: "Harkness research",
  benchmarks: "Benchmarks",
  weightlab: "Weight Lab",
  library: "Library",
  storage: "Storage"
};
function AIResearchBench() {
  const api = useAppApi16();
  const apiRef = useRef18(api);
  apiRef.current = api;
  const assistantButton = useRef18(null);
  const [tab, setTab] = useState22("overview");
  const section = SECTIONS.find((item) => item.views.some((view) => view === tab));
  const [overview, setOverview] = useState22(null);
  const [fusion, setFusion] = useState22(null);
  const [lastSynced, setLastSynced] = useState22("");
  const [busy, setBusy] = useState22("");
  const [error, setError] = useState22(null);
  const [actionNotice, setActionNotice] = useState22("");
  const [actionError, setActionError] = useState22(null);
  const [overviewRefresh, setOverviewRefresh] = useState22(0);
  const refreshVersion = useRef18(0);
  const refreshing = useRef18(false);
  const selecting = useRef18(false);
  const [cliOpen, setCliOpen] = useState22(false);
  const [provider, setProvider] = useState22("harkness");
  const [notebookOpen, setNotebookOpen] = useState22(false);
  const [draftRequest, setDraftRequest] = useState22();
  const [healthOpen, setHealthOpen] = useState22(false);
  const closeHarkness = useCallback3(() => {
    setCliOpen(false);
    assistantButton.current?.focus();
  }, []);
  const openHarknessDraft = useCallback3((text) => {
    setProvider("harkness");
    setNotebookOpen(false);
    setDraftRequest((previous) => ({ id: (previous?.id ?? 0) + 1, text }));
    setCliOpen(true);
  }, []);
  const [theme, setTheme] = useState22(() => {
    try {
      return localStorage.getItem("arb_theme") === "night" ? "night" : "pearl";
    } catch {
      return "pearl";
    }
  });
  function toggleTheme() {
    setTheme((prev) => {
      const next = prev === "pearl" ? "night" : "pearl";
      try {
        localStorage.setItem("arb_theme", next);
      } catch {
      }
      return next;
    });
  }
  const refresh = useCallback3(async (project) => {
    const version = ++refreshVersion.current;
    refreshing.current = true;
    const api2 = apiRef.current;
    const [next, services] = await Promise.allSettled([
      api2.get(`${API}/overview${project ? `?project=${encodeURIComponent(project)}` : ""}`),
      api2.get(`${API}/fusion/status`)
    ]);
    if (version !== refreshVersion.current) return;
    refreshing.current = false;
    setFusion(services.status === "fulfilled" ? services.value : null);
    if (next.status === "fulfilled") {
      setOverview(next.value);
      setLastSynced((/* @__PURE__ */ new Date()).toLocaleTimeString([], { hour12: false }));
      setError(null);
      return true;
    } else {
      setError(next.reason instanceof Error ? next.reason.message : String(next.reason));
      return false;
    }
  }, []);
  useEffect18(() => {
    void refresh();
    const refreshWhenVisible = () => {
      if (!document.hidden && !refreshing.current && !selecting.current) void refresh();
    };
    const timer = window.setInterval(refreshWhenVisible, 5e3);
    document.addEventListener("visibilitychange", refreshWhenVisible);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", refreshWhenVisible);
      refreshVersion.current++;
      refreshing.current = false;
    };
  }, [refresh]);
  useEffect18(() => {
    function onKey(e) {
      if ((e.metaKey || e.ctrlKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === "j") {
        if (e.target instanceof Element && e.target !== document.body && !e.target.closest(".bb-root")) return;
        e.preventDefault();
        e.stopImmediatePropagation();
        if (cliOpen) closeHarkness();
        else setCliOpen(true);
      }
    }
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [cliOpen, closeHarkness]);
  async function selectProject(projectId) {
    if (selecting.current || projectId === overview?.active_project) return;
    selecting.current = true;
    refreshVersion.current++;
    refreshing.current = false;
    setBusy("project");
    setActionError(null);
    setActionNotice("");
    try {
      const selected = await api.post(`${API}/projects/select`, { project_id: projectId });
      if (selected.active_project !== projectId) throw new Error("The requested campaign could not be selected.");
      if (await refresh(projectId)) setOverviewRefresh((value) => value + 1);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    } finally {
      selecting.current = false;
      setBusy("");
    }
  }
  async function controlAction(resource, action) {
    if (busy || resource === "worker" && action === "stop" && workerStopBlocked) return;
    const project = overview?.active_project;
    if (resource === "swarm" && !project) return;
    setBusy(`${resource}:${action}`);
    setActionError(null);
    setActionNotice("");
    try {
      const result = await api.post(`${API}/${resource}/${action}`, resource === "swarm" ? { project_id: project } : {});
      if (result?.ok === false || result?.error) throw new Error(result.error || result.message || result.status);
      const status = result?.message || result?.status?.replace(/_/g, " ");
      if (!status) throw new Error("The operation returned no status. Refresh the workspace to check its state.");
      setActionNotice(`${resource === "worker" ? "MLX worker" : "Campaign swarm"} \xB7 ${status}${result.pid ? ` \xB7 PID ${result.pid}` : ""}`);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    } finally {
      await refresh(project);
      setBusy("");
    }
  }
  async function updateLifecycle(status) {
    const project = overview?.active_project;
    if (!project || busy) return;
    setBusy("lifecycle");
    setActionError(null);
    setActionNotice("");
    try {
      const result = await api.post(`${API}/projects/lifecycle`, { project, status });
      if (result?.ok !== true || result.project !== project || result.lifecycle_status !== status) throw new Error(result?.error || "The campaign update was not confirmed.");
      setActionNotice(`${overview.project?.name || project} \xB7 ${lifecycleLabels[status]}`);
      await refresh(project);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy("");
    }
  }
  const workerOnline = overview?.worker?.state === "online";
  const lockBusy = overview?.worker.kernel_lock?.busy;
  const workerStopBlocked = Boolean(lockBusy || fusion?.metal_lease || overview?.worker.swarm_running || overview?.live_swarm.is_running);
  const leaseLabel = fusion === null ? "unknown" : fusion.metal_lease ? "held" : "idle";
  const studioStatus = fusion?.services?.harkness_studio?.status ?? "unknown";
  const harknessEnabled = fusion?.harkness_workbench_enabled !== false;
  const activeProvider = provider.startsWith("harkness") && !harknessEnabled ? "antigravity" : provider;
  const mlxDaemonStatus = fusion?.services?.mlx_daemon?.status ?? "unknown";
  const omlxStatus = fusion?.local_models?.status ?? "unknown";
  return /* @__PURE__ */ jsxs22("div", { className: "bb-root", "data-theme": theme, children: [
    /* @__PURE__ */ jsx22("style", { children: BENDER_CSS + CAMPAIGN_CSS }),
    /* @__PURE__ */ jsxs22("div", { className: "bb-shell", "data-assistant-open": cliOpen, children: [
      /* @__PURE__ */ jsxs22("div", { className: "bb-main", children: [
        /* @__PURE__ */ jsxs22("header", { className: "bb-app-header", children: [
          /* @__PURE__ */ jsxs22("div", { className: "bb-brand", children: [
            /* @__PURE__ */ jsx22("span", { className: "bb-app-mark", children: /* @__PURE__ */ jsx22(Layers, { size: 23, strokeWidth: 1.6, "aria-hidden": "true" }) }),
            /* @__PURE__ */ jsx22("h1", { children: "AI Research Bench" })
          ] }),
          /* @__PURE__ */ jsxs22("div", { className: "bb-row bb-header-tools", children: [
            /* @__PURE__ */ jsxs22("div", { className: "bb-utility-group", role: "group", "aria-label": "Workspace tools", children: [
              /* @__PURE__ */ jsxs22("button", { type: "button", className: "bb-tool", "aria-label": "Services", title: "Platform services and leases", "aria-controls": "bb-platform-health", "aria-expanded": healthOpen, onClick: () => setHealthOpen((v2) => !v2), children: [
                /* @__PURE__ */ jsx22(Activity, { size: 16, "aria-hidden": "true" }),
                /* @__PURE__ */ jsx22("span", { className: "bb-services-label", children: "Services" }),
                /* @__PURE__ */ jsx22(ChevronDown, { size: 12, "aria-hidden": "true" })
              ] }),
              /* @__PURE__ */ jsx22("button", { type: "button", className: "bb-tool bb-icon-tool", "aria-label": theme === "pearl" ? "Switch to Night theme" : "Switch to Pearl theme", title: theme === "pearl" ? "Switch to Night theme" : "Switch to Pearl theme", onClick: toggleTheme, children: theme === "pearl" ? /* @__PURE__ */ jsx22(Moon, { size: 16 }) : /* @__PURE__ */ jsx22(Sun, { size: 16 }) }),
              /* @__PURE__ */ jsx22("button", { type: "button", className: "bb-tool bb-icon-tool", "aria-label": "Refresh workspace", title: "Refresh workspace", disabled: !!busy, onClick: () => {
                setOverviewRefresh((value) => value + 1);
                void refresh();
              }, children: /* @__PURE__ */ jsx22(RefreshCw, { size: 16, "aria-hidden": "true" }) })
            ] }),
            /* @__PURE__ */ jsxs22("button", { type: "button", ref: assistantButton, className: "bb-tool bb-primary-tool", "aria-controls": "bb-assistant-panel", "aria-expanded": cliOpen, title: "Toggle assistant panel (\u2318/Ctrl J)", onClick: () => setCliOpen((v2) => !v2), children: [
              cliOpen ? /* @__PURE__ */ jsx22(PanelRightClose, { size: 16, "aria-hidden": "true" }) : /* @__PURE__ */ jsx22(PanelRightOpen, { size: 16, "aria-hidden": "true" }),
              "Assistant"
            ] })
          ] })
        ] }),
        healthOpen && /* @__PURE__ */ jsx22("section", { id: "bb-platform-health", "aria-label": "Platform services and leases", children: /* @__PURE__ */ jsxs22(Card7, { children: [
          /* @__PURE__ */ jsxs22("div", { className: "bb-between", style: { marginBottom: 8 }, children: [
            /* @__PURE__ */ jsx22("strong", { children: "Platform Services & Leases" }),
            lastSynced && /* @__PURE__ */ jsxs22("span", { className: "bb-mono bb-muted", children: [
              "Synced ",
              lastSynced
            ] })
          ] }),
          /* @__PURE__ */ jsxs22("div", { className: "bb-row", children: [
            /* @__PURE__ */ jsxs22(Badge8, { variant: workerOnline ? "ok" : "muted", children: [
              "MLX Worker :8437 \xB7 ",
              overview?.worker?.state ?? "unknown"
            ] }),
            /* @__PURE__ */ jsxs22(Badge8, { variant: lockBusy ? "warn" : "muted", children: [
              "Kernel \xB7 ",
              lockBusy == null ? "unknown" : lockBusy ? "busy" : "idle"
            ] }),
            /* @__PURE__ */ jsxs22(Badge8, { variant: fusion?.metal_lease ? "warn" : fusion ? "ok" : "muted", children: [
              "Metal Lease \xB7 ",
              leaseLabel
            ] }),
            harknessEnabled && /* @__PURE__ */ jsxs22(Badge8, { variant: studioStatus === "online" ? "ok" : "muted", children: [
              "Harkness :8420 \xB7 ",
              studioStatus
            ] }),
            /* @__PURE__ */ jsxs22(Badge8, { variant: omlxStatus === "online" ? "ok" : "muted", children: [
              "oMLX :8199 \xB7 ",
              omlxStatus
            ] }),
            /* @__PURE__ */ jsxs22(Badge8, { variant: mlxDaemonStatus === "online" ? "ok" : mlxDaemonStatus === "port_conflict" ? "warn" : "muted", children: [
              "MLX Daemon :8000 \xB7 ",
              mlxDaemonStatus === "port_conflict" ? "port in use by another service" : mlxDaemonStatus
            ] })
          ] })
        ] }) }),
        overview && error && /* @__PURE__ */ jsx22(Card7, { children: /* @__PURE__ */ jsxs22("div", { role: "status", children: [
          /* @__PURE__ */ jsx22("strong", { children: "Showing last loaded workspace." }),
          " ",
          error
        ] }) }),
        actionNotice && /* @__PURE__ */ jsxs22("div", { className: "bb-feedback bb-between", children: [
          /* @__PURE__ */ jsx22("span", { role: "status", children: actionNotice }),
          /* @__PURE__ */ jsx22(Btn9, { onClick: () => setActionNotice(""), children: "Dismiss" })
        ] }),
        actionError && /* @__PURE__ */ jsx22(Card7, { children: /* @__PURE__ */ jsxs22("div", { className: "bb-between", role: "alert", children: [
          /* @__PURE__ */ jsx22("span", { children: actionError }),
          /* @__PURE__ */ jsx22(Btn9, { onClick: () => setActionError(null), children: "Dismiss" })
        ] }) }),
        overview && overview.projects.length > 0 && /* @__PURE__ */ jsx22(
          CampaignSwitcher,
          {
            active: overview.active_project,
            projects: overview.projects,
            switching: busy === "project",
            disabled: !!busy,
            onLifecycle: (status) => void updateLifecycle(status),
            onSelect: (id) => void selectProject(id)
          }
        ),
        /* @__PURE__ */ jsxs22("div", { className: "bb-workspace-bar", children: [
          /* @__PURE__ */ jsx22("nav", { className: "bb-workspace-nav", "aria-label": "Research Bench sections", children: SECTIONS.map((item) => /* @__PURE__ */ jsxs22("button", { type: "button", "aria-current": section === item ? "page" : void 0, onClick: () => {
            if (section !== item) setTab(item.views[0]);
          }, children: [
            /* @__PURE__ */ jsx22(item.icon, { size: 17, "aria-hidden": "true" }),
            item.label
          ] }, item.label)) }),
          section.views.length > 1 && /* @__PURE__ */ jsx22("nav", { className: "bb-view-nav", "aria-label": section.label + " views", children: section.views.map((view) => /* @__PURE__ */ jsx22("button", { type: "button", "aria-current": tab === view ? "page" : void 0, onClick: () => setTab(view), children: VIEW_LABELS[view] }, view)) })
        ] }),
        !overview && error ? /* @__PURE__ */ jsxs22(Card7, { children: [
          /* @__PURE__ */ jsx22(EmptyState7, { title: "Research Bench is unavailable", subtitle: error }),
          /* @__PURE__ */ jsx22(Btn9, { onClick: () => void refresh(), children: "Retry" })
        ] }) : !overview ? /* @__PURE__ */ jsx22(
          EmptyState7,
          {
            title: "Loading AI Research Bench workspace",
            subtitle: "Reading campaign and service status."
          }
        ) : /* @__PURE__ */ jsxs22("div", { className: "bb-tab-panel", "aria-busy": busy === "project" || void 0, children: [
          tab === "overview" && /* @__PURE__ */ jsx22(
            OverviewTab,
            {
              data: overview,
              fusion,
              busy,
              refreshKey: overviewRefresh,
              lastSynced,
              workerStopBlocked,
              onWorkerAction: (a) => void controlAction("worker", a),
              onSwarmAction: (a) => void controlAction("swarm", a),
              onOpenBenchmarks: () => setTab("benchmarks")
            }
          ),
          tab === "benchmarks" && /* @__PURE__ */ jsx22(BenchmarksTab, { activeProject: overview.active_project, campaignName: overview.project?.name, workerOnline }),
          tab === "harkness" && /* @__PURE__ */ jsx22(HarknessResearchTab, { enabled: harknessEnabled, discuss: harknessEnabled ? openHarknessDraft : void 0 }),
          tab === "research" && /* @__PURE__ */ jsx22(ResearchTab, { activeProject: overview.active_project, onOpenLibrary: () => setTab("library"), onOpenHarkness: harknessEnabled ? openHarknessDraft : void 0 }),
          tab === "weightlab" && /* @__PURE__ */ jsx22(WeightLabTab, { activeProject: overview.active_project, workerOnline, onOpenStorage: () => setTab("storage") }),
          tab === "library" && /* @__PURE__ */ jsx22(LibraryTab, { activeProject: overview.active_project }),
          tab === "storage" && /* @__PURE__ */ jsx22(StorageTab, {})
        ] }, `${tab}:${tab === "storage" ? "shared" : overview.active_project}`)
      ] }),
      /* @__PURE__ */ jsx22(
        AssistantDrawer,
        {
          campaignName: overview?.project?.name,
          provider: activeProvider,
          selectProvider: (next) => {
            setProvider(next);
            setNotebookOpen(false);
          },
          harknessEnabled,
          notebookOpen,
          onToggleNotebook: () => setNotebookOpen((current) => !current),
          open: cliOpen,
          draftRequest,
          activeProject: overview?.active_project,
          theme,
          onToggleTheme: toggleTheme,
          onClose: closeHarkness
        }
      )
    ] })
  ] });
}
export {
  AIResearchBench as default
};
/*! Bundled license information:

lucide-react/dist/esm/shared/src/utils.js:
lucide-react/dist/esm/defaultAttributes.js:
lucide-react/dist/esm/Icon.js:
lucide-react/dist/esm/createLucideIcon.js:
lucide-react/dist/esm/icons/activity.js:
lucide-react/dist/esm/icons/archive-restore.js:
lucide-react/dist/esm/icons/archive.js:
lucide-react/dist/esm/icons/arrow-left.js:
lucide-react/dist/esm/icons/arrow-up-right.js:
lucide-react/dist/esm/icons/arrow-up.js:
lucide-react/dist/esm/icons/book-open.js:
lucide-react/dist/esm/icons/boxes.js:
lucide-react/dist/esm/icons/braces.js:
lucide-react/dist/esm/icons/chart-no-axes-combined.js:
lucide-react/dist/esm/icons/check.js:
lucide-react/dist/esm/icons/chevron-down.js:
lucide-react/dist/esm/icons/circle-pause.js:
lucide-react/dist/esm/icons/clipboard-list.js:
lucide-react/dist/esm/icons/cloud-upload.js:
lucide-react/dist/esm/icons/code-xml.js:
lucide-react/dist/esm/icons/columns-2.js:
lucide-react/dist/esm/icons/command.js:
lucide-react/dist/esm/icons/copy.js:
lucide-react/dist/esm/icons/cpu.js:
lucide-react/dist/esm/icons/external-link.js:
lucide-react/dist/esm/icons/file-down.js:
lucide-react/dist/esm/icons/file-pen-line.js:
lucide-react/dist/esm/icons/file-text.js:
lucide-react/dist/esm/icons/flask-conical.js:
lucide-react/dist/esm/icons/folder-git-2.js:
lucide-react/dist/esm/icons/folder-open.js:
lucide-react/dist/esm/icons/folder-search.js:
lucide-react/dist/esm/icons/git-pull-request.js:
lucide-react/dist/esm/icons/hard-drive.js:
lucide-react/dist/esm/icons/history.js:
lucide-react/dist/esm/icons/keyboard.js:
lucide-react/dist/esm/icons/layers.js:
lucide-react/dist/esm/icons/layout-dashboard.js:
lucide-react/dist/esm/icons/list-checks.js:
lucide-react/dist/esm/icons/message-square.js:
lucide-react/dist/esm/icons/messages-square.js:
lucide-react/dist/esm/icons/moon.js:
lucide-react/dist/esm/icons/panel-right-close.js:
lucide-react/dist/esm/icons/panel-right-open.js:
lucide-react/dist/esm/icons/play.js:
lucide-react/dist/esm/icons/plus.js:
lucide-react/dist/esm/icons/refresh-cw.js:
lucide-react/dist/esm/icons/rotate-ccw.js:
lucide-react/dist/esm/icons/shield-check.js:
lucide-react/dist/esm/icons/slash.js:
lucide-react/dist/esm/icons/sliders-horizontal.js:
lucide-react/dist/esm/icons/square.js:
lucide-react/dist/esm/icons/sun.js:
lucide-react/dist/esm/icons/terminal.js:
lucide-react/dist/esm/icons/x.js:
lucide-react/dist/esm/lucide-react.js:
  (**
   * @license lucide-react v0.468.0 - ISC
   *
   * This source code is licensed under the ISC license.
   * See the LICENSE file in the root directory of this source tree.
   *)

@xterm/addon-fit/lib/addon-fit.mjs:
@xterm/xterm/lib/xterm.mjs:
  (**
   * Copyright (c) 2014-2024 The xterm.js authors. All rights reserved.
   * @license MIT
   *
   * Copyright (c) 2012-2013, Christopher Jeffrey (MIT License)
   * @license MIT
   *
   * Originally forked from (with the author's permission):
   *   Fabrice Bellard's javascript vt100 for jslinux:
   *   http://bellard.org/jslinux/
   *   Copyright (c) 2011 Fabrice Bellard
   *)
*/
