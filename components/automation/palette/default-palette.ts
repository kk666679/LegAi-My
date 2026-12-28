// components/automation/palette/default-palette.ts
import type { PaletteItem } from "../types";
import { NODE_LIBRARY, nodeEntryToPaletteItem, PALETTE_CATEGORIES } from "../nodes/node-library";

export const DEFAULT_PALETTE: PaletteItem[] = NODE_LIBRARY.map((entry) => nodeEntryToPaletteItem(entry));

export { PALETTE_CATEGORIES };
