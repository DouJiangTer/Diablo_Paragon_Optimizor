# Paragon Forge

**English** · [简体中文](README.zh-CN.md)

**[Open the web app](https://paragon-forge-d4.doujiang.chatgpt.site)** · [Python CLI](../README.md)

Paste a public Maxroll D4Planner or guide link, choose a goal, and select **Optimize**. Use **Before**, **After**, and **Changes** to compare boards. The interface defaults to English. Select **中文** in the top right to switch to Simplified Chinese. Your browser remembers the choice.

## Run locally

Use Node.js 22. From the `web` directory, run `npm ci` followed by `npm run dev`. For a production build, run `npm run build` and then `npm start`. The hosted site runs on a Vinext Worker. This directory provides a Next.js entry point using the same page, engine, and API route.

## What the web app calculates

The server reads public Maxroll pages and returns the Paragon data. The browser calculates changes using game data version 3.3.0.74415. Three saved examples are available if live imports fail. Export the source link, goal, nodes, and changes as JSON.

- **Whirlwind Push and Endgame** use three precomputed defense presets. Switch War Cry intervals on Push to compare Vulnerable coverage and damage assumptions. Endgame keeps Exploit as the sole Vulnerable source. See the [model notes](../README.md).
- **Other builds** use a local search for single-node swaps that preserve connectivity, glyphs, gates, and orientation. Your goal sets the defense budget. The damage index only estimates the effect of main stat changes using two alternative coefficients. Set your current main stat in **Settings**. The default is 3,000. If no valid improvement is found, the original build stays in place.

For a broader CP-SAT search, use the [Python CLI](../README.md).
