# Member 4 handover

Start with [README.md](README.md). Configure optional accounts and providers in [DEPLOYMENT.md](DEPLOYMENT.md). The four original agents still execute through the existing isolated Python worker. No training is needed for this release.

## Review walkthrough

- Open the home screen and switch between English and Kannada. Open Market insights to review dated historical prices. Select a crop and district.
- Analyse harvest converts kilograms into quintals. For example 250 kg becomes 2.5 quintals. Check that the location belongs to your chosen district. A village centre is approximate. A blue pin marks the point supplied to routing.
- The advanced section contains the original 50 km travel limit and editable costs. Spoilage inputs start at 2% each. A storage limit of zero means today only. Harvest date is optional and has no effect on ranking.
- A real analysis can have no eligible market even with working routes. Review excluded options, data dates, unavailable routes and estimated calendars. A separate outcome covers eligible options without profit.
- In Simulated demo use Sell immediately, Wait and sell, Lower-risk alternative, No eligible market and Wider search. The workflow panel is available there for technical review. These examples use test fixtures dated 14 December 2026.
- Use My farm to sign in by phone if configured. A saved profile and account summaries follow the same verified account across devices. The account pin is optional. Clear the consent box and save to remove it. Signing out clears the active private view. Earlier guest records remain scoped to their original tab.

Run the checks in [TEST_REPORT.md](TEST_REPORT.md) before handing the project to a reviewer. The live dataset, OSRM availability and the date of execution can change real results.
