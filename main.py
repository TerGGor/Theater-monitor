# main.py
from site_checker import load_theater_urls, check_sites_and_log
from mailer import send_change_email


def main():
    print("=== Theater monitor started ===")

    # 1. Load list of theater URLs
    urls = load_theater_urls("theaters.json")

    # 2. Check sites, update state and log
    changed_sites, total_checked = check_sites_and_log(
        urls,
        state_path="site_state.json",
        log_path="changes_log.csv",
    )

    # 3. Print summary to console
    print("\n=== Summary ===")
    print(f"Checked sites: {total_checked}")
    print(f"Changed sites: {len(changed_sites)}")

    if changed_sites:
        print("\nChanges detected:")
        for url in changed_sites:
            print(f"  - {url}")

        # 4. Send email notification
        send_change_email("gortergamanyan@gmail.com", changed_sites)
    else:
        print("\nNo changes detected. No email sent.")


if __name__ == "__main__":
    main()