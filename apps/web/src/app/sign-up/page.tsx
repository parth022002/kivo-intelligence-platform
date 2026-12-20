import { redirect } from "next/navigation";

/** POC mode skips Clerk sign-up and opens the workspace directly. */
export default function SignUpPage() {
  redirect("/app");
}
