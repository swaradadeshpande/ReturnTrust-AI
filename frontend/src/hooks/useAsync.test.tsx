import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { useAsync } from "./useAsync";

const deferred = <T,>() => { let resolve!: (v: T) => void; const promise = new Promise<T>((r) => { resolve = r; }); return { promise, resolve }; };

describe("useAsync", () => {
  it("loads data", async () => {
    const { result } = renderHook(() => useAsync(async () => 42, []));
    expect(result.current.loading).toBe(true);
    await waitFor(() => expect(result.current.data).toBe(42));
    expect(result.current.loading).toBe(false);
  });
  it("surfaces a readable error and can retry", async () => {
    let n = 0;
    const { result } = renderHook(() => useAsync(async () => { if (n++ === 0) throw new Error("boom"); return "ok"; }, []));
    await waitFor(() => expect(result.current.error).toBe("boom"));
    act(() => result.current.reload());
    await waitFor(() => expect(result.current.data).toBe("ok"));
    expect(result.current.error).toBeNull();
  });
  it("ignores a slow, stale response when deps change", async () => {
    const slow = deferred<string>(); const fast = deferred<string>();
    const { result, rerender } = renderHook(({ q }) => useAsync(() => (q === "a" ? slow.promise : fast.promise), [q]), { initialProps: { q: "a" } });
    rerender({ q: "b" });
    await act(async () => { fast.resolve("B"); });
    await waitFor(() => expect(result.current.data).toBe("B"));
    await act(async () => { slow.resolve("A"); });
    expect(result.current.data).toBe("B");
  });
  it("does nothing while disabled", () => {
    let called = false;
    const { result } = renderHook(() => useAsync(async () => { called = true; return 1; }, [], false));
    expect(called).toBe(false); expect(result.current.loading).toBe(false);
  });
});
