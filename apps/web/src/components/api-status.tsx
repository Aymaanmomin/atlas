import { connection } from "next/server";

import { ApiStatusBadge } from "@/components/api-status-badge";
import { getHealth } from "@/lib/api";

/** Server component: checks the API on every request (rendered inside a Suspense boundary). */
export async function ApiStatus() {
  await connection();
  return <ApiStatusBadge health={await getHealth()} />;
}
