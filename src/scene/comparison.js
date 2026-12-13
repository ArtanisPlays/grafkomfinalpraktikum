import { createBuilding } from "./building.js";
import { createFurniture } from "./furniture.js";
import { createStalls } from "./stalls.js";
import { createProps } from "./props.js";
import { createDetails } from "./details.js";
import { createStallClutter } from "./stallClutter.js";

// Loaded only when an original URL comparison switch explicitly omits packages.
export function createComparison(spec, materials) {
  return {
    building: createBuilding(spec, materials),
    furniture: createFurniture(spec, materials),
    stalls: createStalls(spec, materials),
    props: createProps(spec, materials),
    details: createDetails(spec, materials),
    stallClutter: createStallClutter(spec, materials),
  };
}
