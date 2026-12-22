# Mobile

Expo SDK 53 (53.0.27), React Native 0.79.6, React 19; use Node 22.13 or newer (tested locally with Node 22.24). This requires a **development build**, not Expo Go.

Copy `.env.example` to `.env` and set the tenant ID, mobile public-client application ID, API delegated scope (`api://<API_CLIENT_ID>/access_as_user`) and reachable API base URL. Values prefixed `EXPO_PUBLIC_` are embedded in the app; never put secrets there. The API URL must use HTTPS. Only in a development build, setting `EXPO_PUBLIC_ALLOW_LOCAL_HTTP=true` permits HTTP to the exact hosts `localhost`, `127.0.0.1`, or Android emulator host `10.0.2.2`; release builds never allow HTTP. A physical phone needs a reachable HTTPS host.

Register **`todomvp://auth`** as a Mobile and desktop applications redirect URI on the mobile Entra public-client registration, enable public client flows where required, authorize delegated API permission and grant consent. API authorization separately requires an assigned User or Admin app role and an allowlisted Entra user. Owner selection passes `owner_id`; the API enforces Admin for other users. Do not configure a client secret. Authentication uses the system browser and authorization code with PKCE. Tokens are held only in memory and sign-out clears the local session; it does not end the browser's Entra session.

```powershell
cd apps\mobile
npm ci
npx expo prebuild --platform android --no-install
npm run android
npm start
```

For local Android builds install JDK 17, Android SDK platform 35, build tools 35, NDK 27.1.12297006 and CMake 3.22.1, set `JAVA_HOME` and `ANDROID_HOME`, and run an emulator or connect a device with USB debugging. Gradle can install missing SDK components when their licenses are accepted. Prebuild regenerates the ignored native project from `app.json`; no generated native source needs to be tracked. `npm run android` builds and installs the development build; subsequent Metro starts use `npm start`. To build without installing on a device, run `.\gradlew.bat assembleDebug` from `apps\mobile\android`; its expected output is `apps\mobile\android\app\build\outputs\apk\debug\app-debug.apk` (ignored). `eas build --profile development --platform android` is an alternative requiring EAS CLI, an Expo account, configuration and explicit permission for cloud writes; it has not been run here. iOS native builds require macOS and Xcode.

For device acceptance build a **release** APK instead: it embeds the JavaScript bundle and needs no Metro. The Windows 260-character path limit breaks native build tools in deep checkouts (observed in Gradle cache and CMake object paths), so build from a short path. Extract `git archive <commit> apps/mobile contracts` to a short directory such as `C:\t` (`contracts` must stay a sibling of `apps`) and use a short Gradle home such as `GRADLE_USER_HOME=C:\g`. In one shell set `JAVA_HOME`, `ANDROID_HOME`, `ANDROID_USER_HOME`, `CI=1` and the four public `EXPO_PUBLIC_` values from a protected file outside Git, then run from the extracted `apps\mobile`:

```powershell
npm ci
npx --no-install expo prebuild --platform android --no-install
cd android
.\gradlew.bat assembleRelease -PreactNativeArchitectures=arm64-v8a --no-daemon --console plain
```

The generated release build type is signed with Expo's public debug key, so align and re-sign the result with a private POC key kept outside Git: `zipalign -f -P 16 4 app-release.apk aligned.apk`, then `apksigner sign --ks <keystore.p12> --ks-type PKCS12 --ks-key-alias <alias> --ks-pass file:<password-file> --out todo-mvp-release.apk aligned.apk` (never put passwords on a command line). Verify with `apksigner verify --print-certs`, `zipalign -c -P 16 4`, `aapt dump badging` (package, SDK levels, `arm64-v8a`, not debuggable), `aapt dump permissions`, and by searching `assets/index.android.bundle` in the archive for the HTTPS API host. Metro inlines `EXPO_PUBLIC_` values when the bundle task runs and Gradle's bundle task does not track environment changes, so delete `android\app\build` before rebuilding with different values. `app.json` blocks the storage and overlay permissions Expo adds by default and disables Android app-data backup. This route builds only `arm64-v8a`; a 32-bit-only device fails with `INSTALL_FAILED_NO_MATCHING_ABIS`. See the [operations runbook](../../docs/operations-runbook.md#android-release-apk-for-device-acceptance) for installation and the acceptance record for the built artifact's hash.

The client uses the device IANA zone for Today/Upcoming. Date-only input remains a calendar date; date-time inputs accept local `YYYY-MM-DDTHH:mm` or an explicit RFC 3339 offset. Nonexistent local times are rejected; repeated local times require an explicit offset. Existing timestamps retain their offset and precision. Due reminders are checked only while foregrounded, every 15 seconds and after resume/mutations; each `(task id, reminder_at)` is shown once per signed-in session. This is not a background notification service.

Every mutation carries a fresh `X-Request-ID` UUID; DELETE requires a local confirmation and sends `X-Confirm-Destructive: true`. Concurrent mutation taps are suppressed. On an uncertain network/server result the app refreshes the list, pauses other writes and offers replay with the same ID and body or explicit dismissal after checking. Pending IDs are in memory only and are lost on sign-out or app termination; after either, check server state before repeating an operation. The API must atomically deduplicate IDs and enforce its confirmation header. A client-supplied header does not prove a human actually confirmed; it is not an independent approval mechanism. Reminder results are additionally filtered against current non-archived projects; unknown-project reminders are suppressed.

Scoped security overrides update transitive dependencies. No compatible fixed versions exist within the original Metro, `simple-plist`, or Expo CLI dependency ranges. The fail-closed postinstall compatibility script adapts these exact installed files: `node_modules/metro/src/Assets.js`, `node_modules/simple-plist/dist/{parse,stringify,writeFile,writeFileSync}.js`, and `node_modules/@expo/cli/build/src/utils/npm.js`. `node scripts/apply-compat.mjs --list` prints exactly those targets, and the Candidate security workflow installs the dependencies, scans the listed files with the same pinned Semgrep ruleset as the tracked source (this script included), and fails if any is not scanned. Install scripts must run; reevaluate the adaptations when upgrading Expo or Metro.

The direct development dependency on `glob` 7.2.3 keeps npm's hoisted tree reproducible while the Expo callers use the scoped newer version; application code does not import it.

Validate with `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`, and `npx expo install --check`. `build` verifies the Android JavaScript bundle, not a native APK. Native install, browser return and real Entra/API access still require a configured device, registrations and a test user.
