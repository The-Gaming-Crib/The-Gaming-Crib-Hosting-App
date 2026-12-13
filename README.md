# The Gaming Crib Hosting

Apps for the Gaming Crib hosting panels.

**Downloads:** see the [latest release](../../releases/tag/latest). It is rebuilt automatically whenever the code changes, and its title says when it was last updated.

| Platform | What it does |
|---|---|
| Android | Game servers and web hosting panels in one app, with optional app lock, auto login, a banner when a panel is down, and downloads that save to your Downloads folder |
| iPhone and iPad | The same panels, settings, app lock (Face ID, Touch ID or passcode), auto login, down banner and downloads. Downloads go to the share sheet, because iOS has no shared Downloads folder |
| Windows, macOS, Linux | A menu for Game servers, Web hosting and Billing that opens your choice in its own window |

## iPhone and iPad

The release has `The-Gaming-Crib-Hosting-iOS.ipa`. It is **unsigned**, because Apple only allows apps that are signed with an Apple Developer account. Until then you can install it with a sideloading tool such as AltStore or Sideloadly, which sign it with your own Apple ID. With a free Apple ID the install lasts 7 days and then has to be refreshed.

To put the app on TestFlight or the App Store you need the Apple Developer Program (about 99 USD a year). Then the workflow can be extended to sign the app with a certificate and provisioning profile kept in repository secrets, and to upload it to App Store Connect. Apple also reviews apps that only wrap a website, so the app needs to offer more than the website itself (app lock, auto login and the down banner help with that).

## License

MIT, see [LICENSE](LICENSE).

## Privacy

The apps only open The Gaming Crib's own panels. They do not send any data anywhere else. See the [privacy policy](https://thegamingcrib.net/privacy.html).

## Download

Latest builds for every platform: https://github.com/The-Gaming-Crib/The-Gaming-Crib-Hosting-App/releases/latest

The Windows `.exe` is a small launcher that opens The Gaming Crib's hosting panels (game servers, web hosting, billing) in an app window.

## Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

- Authors, reviewers and approvers: Evan ([The Gaming Crib](https://thegamingcrib.net)), the sole maintainer.
- Windows builds are made from the source in this repository by GitHub Actions and are signed only after the maintainer approves each release.
- Privacy policy: this program does not send any data of its own anywhere. It only opens The Gaming Crib's own sites in your browser. See https://thegamingcrib.net/privacy.html
