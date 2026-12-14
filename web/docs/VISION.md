# Kumiho Bot Documentation Vision (VISION)

This file explains the standard template we use when creating our documentation pages, for other developers.

## 🎯 Goal
Our aim is to create pages that are visually rich, reflect the Discord environment, and also contain technical detail (source code etc.), instead of presenting only dry, text-based descriptions for each command.

## 📄 Standard Page Structure

All command pages must be in **MDX (.mdx)** format and follow this order:

1. **Command Name and Basic Description**
   - What does the command do?

2. **Usage**
   - `f.<command_name> <required_argument> [optional_argument]`

3. **Permissions & Limits**
   - **Who Can Use It:** (e.g. Administrator, Member)
   - **Bot Permission:** Which permissions does the bot need?
   - **Cooldown:** (e.g. 5 seconds)
   - **Aliases:** (e.g. `f.bakiye`, `f.bal`)

4. **Visual Output (Discord Simulation)**
   - Using the `<DiscordMessage>` or `<DiscordEmbed>` components, the bot's responses in success or failure scenarios must be simulated. Using a React component is preferred over using a screenshot.

5. **Possible Errors and Solutions**
   - In which cases does it error (e.g. insufficient balance, no permission) and what are the solutions?

6. **Source Code (For the Curious)**
   - Only the part for that command must be cut from the relevant Python block under `Commands/` in the bot's repository and added. This code must be given between ````python ... ```` tags.

7. **Prerequisites and Related Commands (Optional)**
   - If necessary, prerequisites, FAQs, and related command links can be added at the end of the page.

## 🛠️ MDX Components
Our system has a ready-made React component in `src/components/DiscordEmbed.jsx`. You can call and use it in MDX pages by saying `import DiscordEmbed from '@site/src/components/DiscordEmbed';`.

---
*Please stay faithful to this template when adding a new documentation page.*
