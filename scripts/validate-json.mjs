// Validates the pack's JSON files against the schemas in schemas/.
// Usage: node scripts/validate-json.mjs
// Exits with 1 if a schema, a data file or a glob without matches is invalid.

import { globSync, readFileSync } from "node:fs";
import Ajv from "ajv";

/** Each check validates every file matching `files` against `schema`. */
const CHECKS = [
    {
        schema: "schemas/geysermc-mappings.schema.json",
        files: "geysermc/geyser_mappings.json",
    },
    {
        schema: "schemas/java-item-definition.schema.json",
        files: "java/assets/*/items/**/*.json",
    },
    {
        schema: "schemas/java-model.schema.json",
        files: "java/assets/*/models/**/*.json",
    },
];

function readJson(file) {
    return JSON.parse(readFileSync(file, "utf8"));
}

function formatErrors(errors) {
    return errors
        .map((error) => `    ${error.instancePath || "/"} ${error.message}`)
        .join("\n");
}

/** Validates one data file and prints the result; returns true if it is valid. */
function validateFile(validate, file) {
    let data;
    try {
        data = readJson(file);
    } catch (error) {
        console.error(`${file} invalid\n    cannot parse: ${error.message}`);
        return false;
    }
    if (validate(data)) {
        console.log(`${file} valid`);
        return true;
    }
    console.error(`${file} invalid\n${formatErrors(validate.errors)}`);
    return false;
}

/** Runs one check; returns true if the schema and all matching files are valid. */
function runCheck(ajv, check) {
    let validate;
    try {
        validate = ajv.compile(readJson(check.schema));
    } catch (error) {
        console.error(`schema ${check.schema} invalid\n    ${error.message}`);
        return false;
    }
    const files = globSync(check.files).sort();
    if (files.length === 0) {
        console.error(`no files match ${check.files}`);
        return false;
    }
    return files.map((file) => validateFile(validate, file)).every(Boolean);
}

function main() {
    const ajv = new Ajv({ allErrors: true });
    const results = CHECKS.map((check) => runCheck(ajv, check));
    if (!results.every(Boolean)) {
        process.exitCode = 1;
    }
}

main();
