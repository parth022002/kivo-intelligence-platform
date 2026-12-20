import { redirect } from "next/navigation";

/** POC mode skips Clerk sign-in and opens the workspace directly. */
export default function SignInPage() {
  redirect("/app");
}
