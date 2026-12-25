import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ShapBars } from "./ShapBars";
import { RiskBadge, StatusBadge, DecisionBadge } from "./Badges";
import { ScoreRing } from "./ScoreRing";
import { Explanation } from "./Explanation";

describe("ShapBars", () => {
  const drivers = [
    { feature: "COD usage ratio", value: 0.99, shap_contribution: 1.9, category: "transaction" },
    { feature: "account age", value: 900, shap_contribution: -0.4, category: "behavioral" },
  ];
  it("renders one row per driver with signed values", () => {
    render(<ShapBars drivers={drivers} />);
    expect(screen.getAllByRole("listitem").length).toBe(3); // 2 drivers + the axis legend row
    expect(screen.getByText("+1.90")).toBeInTheDocument();
    expect(screen.getByText("−0.40")).toBeInTheDocument();
    expect(screen.getByText(/raises risk/)).toBeInTheDocument();
  });
  it("does not crash on an empty list", () => { render(<ShapBars drivers={[]} />); expect(screen.getByLabelText(/SHAP/)).toBeInTheDocument(); });
});

describe("badges", () => {
  it("risk badge shows level and score", () => { render(<RiskBadge score={87.1} />); expect(screen.getByText(/Critical · 87\.1/)).toBeInTheDocument(); });
  it("low risk below the flag threshold", () => { render(<RiskBadge score={3} />); expect(screen.getByText(/Low · 3\.0/)).toBeInTheDocument(); });
  it("status + decision labels", () => {
    render(<><StatusBadge status="HUMAN_REVIEW" /><DecisionBadge decision="DISABLE_COD" /></>);
    expect(screen.getByText("In review")).toBeInTheDocument(); expect(screen.getByText("Disable COD")).toBeInTheDocument();
  });
  it("unknown values degrade gracefully", () => { render(<StatusBadge status="WEIRD_STATE" />); expect(screen.getByText("Weird state")).toBeInTheDocument(); });
});

describe("ScoreRing", () => {
  it("is accessible and clamps out-of-range values", () => { render(<ScoreRing value={140} label="Risk" />); expect(screen.getByRole("img", { name: /100\.0 out of 100/ })).toBeInTheDocument(); });
});

describe("Explanation", () => {
  it("labels template text honestly", () => { render(<Explanation reason="r" action="a" source="fallback_template" />); expect(screen.getByText("Template-phrased")).toBeInTheDocument(); });
  it("labels LLM text", () => { render(<Explanation reason="r" action="a" source="claude" />); expect(screen.getByText("AI-phrased")).toBeInTheDocument(); });
});
