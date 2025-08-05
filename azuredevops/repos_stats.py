import csv
import requests
from requests.auth import HTTPBasicAuth

# == Usage ==
# This script collects statistics about repositories in Azure DevOps.
# It retrieves information such as project names, repository names, default branches,
# last commit dates, branch counts, policy counts, and checks for README and LICENSE files.
# The data is then exported to a CSV file for easy analysis.
#
# === Instructions ===
# 1. Install the required libraries:
#    pip install requests
# 2. Replace `your-org` with your Azure DevOps organization name.
# 3. Replace `your-pat` with your Personal Access Token (PAT) from Azure DevOps.
# 4. Run the script:
#    python repos_stats.py

# === Configuration ===
ORGANIZATION = "your-org"  # 🔁 Replace with your Azure DevOps organization
PAT = "your-pat"  # 🔁 Replace with your Personal Access Token
BASE_URL = f"https://dev.azure.com/{ORGANIZATION}"
API_VERSION = "7.1-preview.1"
AUTH = HTTPBasicAuth("", PAT)


# === Fetch Projects ===
def get_projects():
    url = f"{BASE_URL}/_apis/projects?api-version=7.1-preview.4"
    response = requests.get(url, auth=AUTH)
    response.raise_for_status()
    return response.json().get("value", [])


# === Fetch Repositories in a Project ===
def get_repositories(project):
    url = f"{BASE_URL}/{project}/_apis/git/repositories?api-version={API_VERSION}"
    response = requests.get(url, auth=AUTH)
    response.raise_for_status()
    return response.json().get("value", [])


# === Get Branches ===
def get_branches(project, repo_id):
    url = f"{BASE_URL}/{project}/_apis/git/repositories/{repo_id}/refs?filter=heads/&api-version={API_VERSION}"
    response = requests.get(url, auth=AUTH)
    response.raise_for_status()
    return response.json().get("value", [])


# === Get Policies ===
def get_policies(project, repo_id):
    url = f"{BASE_URL}/{project}/_apis/policy/configurations?repositoryId={repo_id}&api-version={API_VERSION}"
    response = requests.get(url, auth=AUTH)
    response.raise_for_status()
    return response.json().get("value", [])


# === Get Last Commit on Default Branch ===
def get_last_commit_date(project, repo_id, branch_ref):
    if not branch_ref or not branch_ref.startswith("refs/heads/"):
        return "N/A"
    branch_name = branch_ref.replace("refs/heads/", "")
    url = f"{BASE_URL}/{project}/_apis/git/repositories/{repo_id}/commits?searchCriteria.itemVersion.version={branch_name}&$top=1&api-version={API_VERSION}"
    response = requests.get(url, auth=AUTH)
    response.raise_for_status()
    commits = response.json().get("value", [])
    return commits[0]["committer"]["date"] if commits else "N/A"


# === Check for README and LICENSE ===
def check_readme_and_license(project, repo_id):
    url = f"{BASE_URL}/{project}/_apis/git/repositories/{repo_id}/items?scopePath=/&recursionLevel=Full&includeContentMetadata=true&api-version={API_VERSION}"
    response = requests.get(url, auth=AUTH)
    response.raise_for_status()
    items = response.json().get("value", [])
    readme = license = "No"
    for item in items:
        path = item.get("path", "").lower()
        if "readme" in path:
            readme = "Yes"
        if "license" in path:
            license = "Yes"
    return readme, license


# === Main Function to Gather Data ===
def gather_repo_stats():
    data = []
    projects = get_projects()
    for project in projects:
        project_name = project["name"]
        repos = get_repositories(project_name)

        for repo in repos:
            repo_id = repo["id"]
            repo_name = repo["name"]
            repo_url = repo["webUrl"]
            default_branch = repo.get("defaultBranch", "")
            branches = get_branches(project_name, repo_id)
            policies = get_policies(project_name, repo_id)
            last_commit = get_last_commit_date(project_name, repo_id, default_branch)
            readme, license = check_readme_and_license(project_name, repo_id)

            data.append(
                {
                    "Project": project_name,
                    "Repository": repo_name,
                    "Repository URL": repo_url,
                    "Default Branch": default_branch.replace("refs/heads/", ""),
                    "Last Commit Date": last_commit,
                    "Branch Count": len(branches),
                    "Policy Count": len(policies),
                    "Created Date": repo.get("createdDate", "N/A"),
                    "Size (Bytes)": repo.get("size", 0),
                    "Has README": readme,
                    "Has LICENSE": license,
                }
            )
    return data


# === Export to CSV ===
def export_to_csv(data, filename="azure_devops_repo_stats.csv"):
    if not data:
        print("No data found.")
        return
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    print(f"✅ Data exported to {filename}")


# === Run Script ===
if __name__ == "__main__":
    print("🔄 Collecting repository statistics...")
    stats = gather_repo_stats()
    export_to_csv(stats)
