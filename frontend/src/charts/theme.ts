export const AXIS = { stroke: "#8a96b0", fontSize: 12 } as const;
export const GRID = "#e9eef7";
export const COLORS = { brand: "#3b6cf0", accent: "#7c5cf0", teal: "#14b8a6", amber: "#d99a0b", orange: "#e2751d", red: "#d6334a", slate: "#94a3b8" };
export const DECISION_COLOR: Record<string, string> = {
  APPROVE_RETURN: COLORS.teal, REQUIRE_INSPECTION_PROOF: COLORS.amber, DISABLE_COD: COLORS.orange, REJECT_RETURN: COLORS.red,
};
export const tooltipStyle = { borderRadius: 10, border: "1px solid #e3e8f2", boxShadow: "0 4px 12px rgba(17,39,95,.08)", fontSize: 12 };
