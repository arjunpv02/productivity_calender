# Android (.apk)
Needs: Node.js 18+, JDK 17+, Android Studio (Android SDK).
```
npm install
npx cap add android      # creates the android/ project (once)
npx cap sync android     # run again after changing www/
npx cap open android     # opens Android Studio: Build > Build APK(s)
```
Or from the terminal: `cd android && ./gradlew assembleDebug`
-> `android/app/build/outputs/apk/debug/app-debug.apk`

Install on the phone: copy the .apk over and allow "install unknown apps".
Tip: for the system status-bar to match the black theme, add `@capacitor/status-bar` later if it looks off.
