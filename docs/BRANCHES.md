# Branches

The features live on 16 numbered branches, `feature/01-...` to `feature/16-...`. They are one line: every branch
starts from the one before it, the first one from WTP's `develop`. There are no merge commits in it. A branch holds
one commit per feature; the text of the commit lists the original commits it was made of.

So `feature/16-col-dragger` contains everything, and `feature/06-automations-smalle-expert-queue` is all of
FeldherrTilly's features together with the expert queue, without barra81's windows.

```mermaid
flowchart LR
    develop(["develop<br/>(mirror of WTP)"])
    subgraph hannes["FeldherrTilly's features"]
        b01["01 fixes-performance"] --> b02["02 balancing"] --> b03["03 maps-art"] --> b04["04 trade-routes"] --> b05["05 ai-war-forts"] --> b06["06 automations-smalle-expert-queue"]
    end
    subgraph barra["barra81's features"]
        b07["07 ai-brakes-performance"] --> b08["08 acato-enhanced-canals"] --> b09["09 smalle-oos-fixes"] --> b10["10 import-export-window"] --> b11["11 hud-and-tooltips"]
        b11 --> b12["12 colonist-waypoints"] --> b13["13 qol-and-game-options"] --> b14["14 trade-route-logic"] --> b15["15 large-logistics-manager"] --> b16["16 col-dragger"]
    end
    develop --> b01
    b06 --> b07
```

| Branch `feature/...` | Contains (former branches) |
|---|---|
| `01-fixes-performance` | newer translations of WTP, tools and docs, `performance`, `independent_fixes`, `fix-clear-specialty-crash`, `fix-native-trade-negative-cargo` |
| `02-balancing` | `balancing-economy`, `balancing-misc`, `balancing-natives`, `balancing_transport`, `bought-native-land-stays`, `military-upkeep`, `rebalanced`, `market-boom-event`, the maximum tax rate and the king's events |
| `03-maps-art` | `maps`, `art-cities-improvements` |
| `04-trade-routes` | `trade-routes`, `auto-market-imports` |
| `05-ai-war-forts` | `ai`, `fix/ai-map-reveal`, `siege-warfare_and_advanced-war-ai`, `forts-control-trade`, `forts-control-trade-ai`, `human-action-log` |
| `06-automations-smalle-expert-queue` | `treasure-automation`, `colonist-automation`, `patrol`, `human-pioneer-plan`, `smalle-expert-queue`, `expert-queue-europe` |
| `07-ai-brakes-performance` | `crash-log`, `ai-performance`, `warship-path-pruning`, `ai-city-brake`, `ai-gold-log`, the timing log |
| `08-acato-enhanced-canals` | `acato-enhanced-canals` |
| `09-smalle-oos-fixes` | `smalle-oos-fixes` |
| `10-import-export-window` | `ui-helpers`, `transfer-amount-window`, `import-export-window` |
| `11-hud-and-tooltips` | `hud-message-panel`, `nested-tooltip`, `port-ring`, `native-trade-report`, `fix-missing-event-functions`, `diplomacy-nearest-settlement`, `market-boom` |
| `12-colonist-waypoints` | `colonist-waypoints` |
| `13-qol-and-game-options` | `city-view-bonus-icons`, `game-options-upkeep`, `qol-and-game-options`, `shift-click-actions`, `building-upgrade`, `profession-batch`, `turn-time-display` |
| `14-trade-route-logic` | `trade-route-logic` |
| `15-large-logistics-manager` | `transport-statistics`, `large-logistics-manager` |
| `16-col-dragger` | popups in the middle of the screen (`col_dragger`) |

## Other branches

| Branch | Role |
|---|---|
| `develop` | unchanged mirror of WTP's `develop`; never commit to it |
| `main` | the play and release branch (protected, changes only by pull request) |
| `barras/wtp-based/all-with-hannes` | the test branch: all features plus the changes that are still being tested |
| `feature/fix-clear-specialty-crash`, `feature/fix-missing-event-functions`, `feature/fix-native-trade-negative-cargo` | fixes of bugs of WTP itself, each directly on `develop`, so that they can be offered to WTP as pull requests; the line contains them too |
| `feature/optional-message-sounds` | on purpose not part of the line and not in the test branch |

## How a change gets in

1. New work is tested on the test branch.
2. When it is done, it goes into the commit of its feature. The branches after it are moved on top of the changed one:
   `git rebase --update-refs` on `feature/16-col-dragger` moves all of them in one go.
3. Work that belongs to no branch gets the next free number.

Only the last branch is what has been played and tested. The branches before it are checked for syntax (C++, Python,
XML) and for names that only a later branch defines, but they were not built and played one by one.
