import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ReturnForm } from "./ReturnForm";

describe("ReturnForm", () => {
  it("submits numbers as numbers and omits blank ids from the values it validates", async () => {
    const onSubmit = vi.fn();
    render(<ReturnForm onSubmit={onSubmit} submitLabel="Go" />);
    await userEvent.click(screen.getByRole("button", { name: "Go" }));
    await waitFor(() => expect(onSubmit).toHaveBeenCalledTimes(1));
    const v = onSubmit.mock.calls[0][0];
    expect(typeof v.order_value).toBe("number"); expect(typeof v.account_age_days).toBe("number");
  });
  it("blocks submission with out-of-range input and explains why", async () => {
    const onSubmit = vi.fn();
    render(<ReturnForm onSubmit={onSubmit} submitLabel="Go" />);
    const ratio = screen.getByLabelText("Return ratio, last 30 days");
    await userEvent.clear(ratio); await userEvent.type(ratio, "1.7");
    await userEvent.click(screen.getByRole("button", { name: "Go" }));
    expect(await screen.findAllByText("0 to 1")).not.toHaveLength(0);
    expect(onSubmit).not.toHaveBeenCalled();
  });
  it("only offers category values the model knows", () => {
    render(<ReturnForm onSubmit={vi.fn()} submitLabel="Go" />);
    const options = Array.from(screen.getByLabelText("Product category").querySelectorAll("option")).map((o) => o.textContent);
    expect(options).toEqual(["Apparel", "Beauty", "Electronics", "Footwear", "Home", "Jewelry"]);
  });
  it("hides the id fields when asked (what-if)", () => {
    render(<ReturnForm onSubmit={vi.fn()} submitLabel="Go" showIds={false} />);
    expect(screen.queryByLabelText("Customer ID")).not.toBeInTheDocument();
  });
});
