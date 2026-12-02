import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // FR : Redéfinit les exclusions par défaut de eslint-config-next.
  // EN : Override default ignores of eslint-config-next.
  globalIgnores([
    // FR : Exclusions par défaut de eslint-config-next.
    // EN : Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
  ]),
]);

export default eslintConfig;
