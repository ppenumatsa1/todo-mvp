import { readFileSync, writeFileSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { fileURLToPath, URL } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const listOnly = process.argv.includes("--list");
const packages = [
  ["metro", "0.82.5"],
  ["simple-plist", "1.3.1"],
  ["@expo/cli", "0.24.24"],
];
for (const [name, expected] of packages) {
  const info = JSON.parse(
    readFileSync(
      join(root, "node_modules", ...name.split("/"), "package.json"),
      "utf8",
    ),
  );
  if (info.version !== expected) {
    throw new Error(
      `Reevaluate ${name} compatibility: expected ${expected}, found ${info.version}`,
    );
  }
}

const changes = [];
const targets = [];
function prepare(target, before, after) {
  const file = join(root, "node_modules", ...target.split("/"));
  targets.push(file);
  const text = readFileSync(file, "utf8").replace(/\r\n/g, "\n");
  if (text.includes(after) && !text.includes(before)) return;
  if (text.split(before).length !== 2 || text.includes(after)) {
    throw new Error(
      `Unexpected dependency source in ${target}; refusing to modify it`,
    );
  }
  changes.push([file, text.replace(before, after)]);
}

prepare(
  "metro/src/Assets.js",
  'const getImageSize = require("image-size");',
  `const { imageSize } = require("image-size");
function getImageSize(input) {
  if (typeof input !== "string") {
    return imageSize(input);
  }
  const file = fs.openSync(input, "r");
  try {
    const size = Math.min(fs.fstatSync(file).size, 512 * 1024);
    const content = Buffer.alloc(size);
    const bytesRead = fs.readSync(file, content, 0, size, 0);
    return imageSize(content.subarray(0, bytesRead));
  } finally {
    fs.closeSync(file);
  }
}`,
);

for (const name of ["parse", "stringify", "writeFile", "writeFileSync"]) {
  prepare(
    `simple-plist/dist/${name}.js`,
    'var plist_1 = __importDefault(require("plist"));',
    'var plist_1 = { default: require("plist") };',
  );
}

prepare(
  "@expo/cli/build/src/utils/npm.js",
  `    await pipeline(stream, transformStream, (0, _tar().extract)({
        cwd,
        filter,
        onentry: (0, _createFileTransform.createEntryResolver)(name),
        strip: strip ?? 1
    }, fileList));`,
  `    try {
        await Promise.all([
            pipeline(stream, transformStream),
            (0, _tar().extract)({
                input: transformStream,
                cwd,
                filter,
                onentry: (0, _createFileTransform.createEntryResolver)(name),
                strip: strip ?? 1
            }, fileList)
        ]);
    } catch (error) {
        stream.destroy();
        transformStream.destroy();
        throw error;
    }`,
);

if (listOnly) {
  for (const file of targets) {
    console.log(relative(process.cwd(), file).split(sep).join("/"));
  }
} else {
  for (const [file, text] of changes) writeFileSync(file, text, "utf8");
}
