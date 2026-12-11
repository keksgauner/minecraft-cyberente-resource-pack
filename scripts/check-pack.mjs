// Consistency checks that JSON schemas cannot express:
// version sync (package.json = bedrock/manifest.json), referenced textures/models/sounds exist,
// glyph escapes in Java fonts are valid.
// Usage: node scripts/check-pack.mjs
// Exits with 1 and prints file + key for every problem.

import { existsSync, globSync, readFileSync } from "node:fs";

const errors = [];

function fail(file, key, message) {
    errors.push(`${file} ${key}: ${message}`);
}

function readJson(file) {
    return JSON.parse(readFileSync(file, "utf8"));
}

/** Splits "ns:path" (namespace defaults to minecraft). */
function splitId(id) {
    const index = id.indexOf(":");
    return index < 0
        ? ["minecraft", id]
        : [id.slice(0, index), id.slice(index + 1)];
}

/** Checks that the file behind a resource location exists; vanilla (minecraft:) content is not part of the pack. */
function checkResource(file, key, id, folder, extension) {
    const [namespace, path] = splitId(id);
    if (
        namespace === "minecraft" &&
        !existsSync(`java/assets/minecraft/${folder}/${path}${extension}`)
    ) {
        return;
    }
    const target = `java/assets/${namespace}/${folder}/${path}${extension}`;
    if (!existsSync(target)) {
        fail(file, key, `"${id}" -> missing ${target}`);
    }
}

function checkVersions() {
    const [major, minor, patch] = readJson("package.json")
        .version.split(".")
        .map(Number);
    const expected = JSON.stringify([major, minor, patch]);
    const manifest = readJson("bedrock/manifest.json");
    const versions = [
        ["header.version", manifest.header?.version],
        ...(manifest.modules ?? []).map((module, i) => [
            `modules[${i}].version`,
            module.version,
        ]),
    ];
    for (const [key, value] of versions) {
        if (JSON.stringify(value) !== expected) {
            fail(
                "bedrock/manifest.json",
                key,
                `${JSON.stringify(value)} differs from package.json version ${expected}`,
            );
        }
    }
}

function checkModelFile(file) {
    const model = readJson(file);
    for (const [name, value] of Object.entries(model.textures ?? {})) {
        if (typeof value === "string" && !value.startsWith("#")) {
            checkResource(file, `textures.${name}`, value, "textures", ".png");
        }
    }
    if (
        typeof model.parent === "string" &&
        !model.parent.startsWith("builtin/")
    ) {
        checkResource(file, "parent", model.parent, "models", ".json");
    }
}

/** Collects every {"type": "minecraft:model", "model": ...} reference of an item definition. */
function* modelReferences(node, path) {
    if (Array.isArray(node)) {
        for (const [i, child] of node.entries())
            yield* modelReferences(child, `${path}[${i}]`);
    } else if (node && typeof node === "object") {
        for (const [key, child] of Object.entries(node)) {
            if (key === "model" && typeof child === "string")
                yield [`${path}.model`, child];
            else yield* modelReferences(child, `${path}.${key}`);
        }
    }
}

function checkItemFile(file) {
    for (const [key, id] of modelReferences(readJson(file), "")) {
        checkResource(file, key.slice(1), id, "models", ".json");
    }
}

function checkSounds(file) {
    for (const [event, entry] of Object.entries(readJson(file))) {
        for (const [i, sound] of (entry.sounds ?? []).entries()) {
            const id = typeof sound === "string" ? sound : sound.name;
            checkResource(file, `${event}.sounds[${i}]`, id, "sounds", ".ogg");
        }
    }
}

/** Valid glyph definition: only \uXXXX escapes for private-use chars, equal row lengths per bitmap. */
function checkFont(file) {
    const raw = readFileSync(file, "utf8");
    if (/[-]/u.test(raw)) {
        fail(
            file,
            "chars",
            "literal private-use character; write glyphs as \\uXXXX escape",
        );
    }
    for (const match of raw.matchAll(/\\u([0-9a-zA-Z]{0,4})/g)) {
        if (!/^[0-9A-F]{4}$/.test(match[1])) {
            fail(
                file,
                "chars",
                `invalid unicode escape "\\u${match[1]}" (need 4 hex digits, uppercase)`,
            );
        }
    }
    for (const [i, provider] of readJson(file).providers.entries()) {
        const key = `providers[${i}]`;
        if (provider.type === "bitmap") {
            checkResource(file, `${key}.file`, provider.file, "textures", "");
            const lengths = new Set(
                provider.chars.map((row) => [...row].length),
            );
            if (lengths.size > 1)
                fail(file, `${key}.chars`, "rows have different glyph counts");
        } else if (provider.type === "ttf") {
            checkResource(file, `${key}.file`, provider.file, "font", "");
        }
    }
}

function checkBedrockTextures(file) {
    for (const [name, entry] of Object.entries(
        readJson(file).texture_data ?? {},
    )) {
        const paths = Array.isArray(entry.textures)
            ? entry.textures
            : [entry.textures];
        for (const path of paths) {
            const target = typeof path === "string" ? path : path?.path;
            if (
                target &&
                !["png", "tga"].some((ext) =>
                    existsSync(`bedrock/${target}.${ext}`),
                )
            ) {
                fail(
                    file,
                    `texture_data.${name}.textures`,
                    `"${target}" -> missing bedrock/${target}.png`,
                );
            }
        }
    }
}

function checkGeyserMappings(file) {
    for (const [item, definitions] of Object.entries(
        readJson(file).items ?? {},
    )) {
        for (const [i, definition] of definitions.entries()) {
            // Flag models are generated by the plugin at runtime (see the plugin's flag docs), not shipped in the pack.
            if (
                definition.model &&
                !definition.model.startsWith("cyberente:flag_")
            ) {
                checkResource(
                    file,
                    `items.${item}[${i}].model`,
                    definition.model,
                    "items",
                    ".json",
                );
            }
        }
    }
}

function forEachFile(pattern, check) {
    for (const file of globSync(pattern).sort()) check(file);
}

function main() {
    checkVersions();
    forEachFile("java/assets/*/models/**/*.json", checkModelFile);
    forEachFile("java/assets/*/items/**/*.json", checkItemFile);
    forEachFile("java/assets/*/sounds.json", checkSounds);
    forEachFile("java/assets/*/font/*.json", checkFont);
    forEachFile("bedrock/textures/item_texture.json", checkBedrockTextures);
    forEachFile("geysermc/geyser_mappings.json", checkGeyserMappings);
    if (errors.length > 0) {
        console.error(
            `${errors.length} problem(s):\n${errors.map((e) => `  ${e}`).join("\n")}`,
        );
        process.exitCode = 1;
    } else {
        console.log("pack consistency valid");
    }
}

main();
