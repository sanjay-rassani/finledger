"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useEffect, useState, type ReactNode } from "react";

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { staleTime: 30_000, refetchOnWindowFocus: false },
        },
      }),
  );

  useEffect(() => {
    // Accessibility auditing in development only (Req §13 axe-core).
    if (process.env.NODE_ENV !== "production") {
      void (async () => {
        const axe = (await import("@axe-core/react")).default;
        const React = await import("react");
        const ReactDOM = await import("react-dom");
        axe(React, ReactDOM, 1000);
      })();
    }
  }, []);

  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
