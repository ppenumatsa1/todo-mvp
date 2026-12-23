import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { mkdir, readFile, rm } from "node:fs/promises";
import { createHash } from "node:crypto";
import path from "node:path";
import { Readable } from "node:stream";

const requireFromApp = createRequire(path.resolve("package.json"));
const fixture = path.resolve("tests", "fixtures", "pixel.png");

test("Android autolinking includes nested Expo startup and authentication modules", () => {
  const cli = requireFromApp.resolve(
    "expo-modules-autolinking/bin/expo-modules-autolinking.js",
  );
  for (const projectRoot of [process.cwd(), path.resolve("android")]) {
    const result = JSON.parse(
      execFileSync(
        process.execPath,
        [
          cli,
          "resolve",
          "--platform",
          "android",
          "--json",
          "--project-root",
          projectRoot,
        ],
        { encoding: "utf8" },
      ),
    ) as {
      modules: {
        packageName: string;
        projects: { modules: string[] }[];
        plugins?: { id: string }[];
      }[];
    };
    for (const name of [
      "expo-asset",
      "expo-constants",
      "expo-file-system",
      "expo-application",
      "expo-crypto",
      "expo-linking",
      "expo-web-browser",
    ]) {
      const module = result.modules.find((entry) => entry.packageName === name);
      assert.ok(
        module?.projects.some((project) => project.modules.length > 0),
        `${name} must have a native module when resolving from ${projectRoot}`,
      );
    }
    assert.ok(
      result.modules
        .find((entry) => entry.packageName === "expo-modules-core")
        ?.plugins?.some((plugin) => plugin.id === "expo-module-gradle-plugin"),
      `The core Gradle plugin must resolve from ${projectRoot}`,
    );
  }
});

test("compatibility script lists exactly the installed files it adapts", () => {
  const output = execFileSync(
    process.execPath,
    [path.resolve("scripts", "apply-compat.mjs"), "--list"],
    { encoding: "utf8" },
  );
  assert.deepEqual(output.trim().split("\n"), [
    "node_modules/metro/src/Assets.js",
    "node_modules/simple-plist/dist/parse.js",
    "node_modules/simple-plist/dist/stringify.js",
    "node_modules/simple-plist/dist/writeFile.js",
    "node_modules/simple-plist/dist/writeFileSync.js",
    "node_modules/@expo/cli/build/src/utils/npm.js",
  ]);
});

test("Metro reads image dimensions from buffers and file paths", async () => {
  const metro = requireFromApp("metro/src/Assets") as {
    getAssetSize: (
      type: string,
      content: Buffer,
      name: string,
    ) => { width: number; height: number };
    getAssetData: (
      file: string,
      localPath: string,
      plugins: string[],
      platform: string,
      publicPath: string,
    ) => Promise<{ width: number; height: number }>;
  };
  assert.deepEqual(metro.getAssetSize("png", readFileSync(fixture), fixture), {
    width: 1,
    height: 1,
  });
  const result = await metro.getAssetData(
    fixture,
    "pixel.png",
    [],
    "android",
    "/assets",
  );
  assert.equal(result.width, 1);
  assert.equal(result.height, 1);
});

test("Expo plist and tar callers retain their required APIs", async () => {
  const plist = requireFromApp("simple-plist") as {
    stringify: (value: object) => string;
    parse: (value: string) => unknown;
  };
  assert.deepEqual(plist.parse(plist.stringify({ title: "test" })), {
    title: "test",
  });
  const tar = requireFromApp("tar") as {
    c: (options: object, files: string[]) => ReadableStream<Uint8Array>;
  };
  const cli = requireFromApp("@expo/cli/build/src/utils/npm.js") as {
    extractNpmTarballAsync: (
      input: Readable,
      options: {
        cwd: string;
        strip: number;
        name: string;
        checksumAlgorithm: string;
      },
    ) => Promise<string>;
  };
  const output = path.resolve("tests", "extracted-compat");
  const archive = Buffer.from(
    await new Response(
      tar.c({ cwd: path.dirname(fixture) }, [
        "pixel.png",
        "gitignore",
        "HelloWorld.txt",
      ]),
    ).arrayBuffer(),
  );
  await mkdir(output);
  try {
    const checksum = await cli.extractNpmTarballAsync(
      Readable.from([archive]),
      {
        cwd: output,
        strip: 0,
        name: "TodoMvp",
        checksumAlgorithm: "sha256",
      },
    );
    assert.equal(checksum, createHash("sha256").update(archive).digest("hex"));
    assert.deepEqual(
      await readFile(path.join(output, "pixel.png")),
      readFileSync(fixture),
    );
    assert.deepEqual(
      await readFile(path.join(output, ".gitignore")),
      await readFile(path.join(path.dirname(fixture), "gitignore")),
    );
    assert.deepEqual(
      await readFile(path.join(output, "TodoMvp.txt")),
      await readFile(path.join(path.dirname(fixture), "HelloWorld.txt")),
    );
  } finally {
    await rm(output, { recursive: true, force: true });
  }
});
