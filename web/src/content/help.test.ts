import { describe, expect, it } from "vitest";

import { HELP_SECTIONS } from "./help";

describe("messaging access documentation", () => {
  it("explains messaging as ordinary DM and group access, not an owner or coding grant", () => {
    const security = HELP_SECTIONS.find((section) => section.id === "security")!
      .body.replace(/\s+/g, " ");
    expect(security).toContain("Messaging is available to every admitted user in DMs and groups");
    expect(security).toContain("no admin status or trusted coding grant is needed");
    expect(security).not.toContain("luna_settings, messaging and cronjob cannot be granted");
    expect(security).toContain("disable messaging in Config → toolsets");
    expect(security).toContain("Local file attachments require host file access");
  });
});
