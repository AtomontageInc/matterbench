# Can each player see the other move?

## Reason for the extra measurement

The Evolving World brief asks two clients to observe each other moving. On a field run with Qwen3 4B, seed 754, we saw positions (0, 0, 3) and (1.5, 0, 3) at the ninth and tenth turns. The first position was also the starting point. The first player had pressed A four times without going anywhere. The second player had pressed D four times. Each tab had correctly received the other player's final coordinates.

The old rule checked for two different final positions and matching replicas. Those observations cannot establish that **both** players moved. We found this while reviewing the town histories, after seeing outcomes and inspecting the geometry. A first step east looked possible in the suspect town. This is a sponsor-run diagnostic. It was designed after sampling started and is separate from the original allocation plan.

## Rule for the replay and future controlled tests

Keep the original A and D sequences and the original puzzle, pickup, victory and reset sequence. Record the two original starting positions, both endpoints and their replicas. Finish the other checks before collecting new inputs. This avoids opening a gate or collecting a coin during the new movement test.

1. Reset the players with R. Require the local position and the visible peer object on each page to agree with the shared starting point.
2. On page one, try A, D, W and S in that order. On page two, try D, A, W and S in that order. Use single key presses. Stop each sequence at the first horizontal move. A blocked direction alone does not establish that a player cannot move.
3. For each page require a changed local position and a corresponding change at the other page's peer object. The remote position must match the new local position. Use the same 700 ms observation window as the original test. Do not retry a move that failed to replicate.
4. Require both directions. Two clients can take the same step. The test compares each avatar to its own earlier position. Different final coordinates alone never suffice.

Run this on all eligible archived controlled Treasure Island scenes and both final turns of Evolving World. Recheck the preceding eighth turn against the new request when replaying the transition. A rejected or unavailable scene stays unobserved. Keep earlier pilots, authored controls and the field study separate. Preserve the original records and identify any verdict changes. Use dedicated controls for a blocked initial direction, missing walking surfaces and disconnected clients.

This checks local communication across two pages of one browser profile. It reads positions on the rendered scene objects. It does not check whether a camera frames the other avatar, whether someone can join from the Internet, whether pickups are shared or how much the model implemented. The player supplies communication when the submitted scene enables cooperation. Item contribution has its own check.
