# Horizon architecture

The current local viewer runs the avatar and Orchid editor. Saved Looks uses browser local storage. A character card is a JSON document with `format`, `version`, `name`, `base`, and `appearance`; version 1 accepts the `crimson-orchid` base only. `client/character-card.js` validates a finite set of appearance fields. The existing Orchid `setLook` performs model-specific validation and applies changes. Import applies an appearance for review; saving it remains a separate user action.

Cards contain no model geometry, wearables, permissions, memories, prompts, conversation records, credentials, or network endpoints. An imported wearable blocks export because the card cannot resolve its dependency. No account, community API, marketplace, payments, synchronization, or remote distribution service exists in this increment.
