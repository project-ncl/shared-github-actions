
# Table of Contents

<!-- START doctoc generated TOC please keep comment here to allow auto update -->
<!-- DON'T EDIT THIS SECTION, INSTEAD RE-RUN doctoc TO UPDATE -->

- [Introduction](#introduction)
- [Available Workflows](#available-workflows)
  - [Maven CI (`maven-ci.yml`)](#maven-ci-maven-ciyml)
  - [Gradle CI (`gradle-ci.yml`)](#gradle-ci-gradle-ciyml)
  - [SBT CI (`sbt-ci.yml`)](#sbt-ci-sbt-ciyml)
  - [NPM CI (`npm-ci.yml`)](#npm-ci-npm-ciyml)
  - [Mend CI (`mend-ci.yml`)](#mend-ci-mend-ciyml)
  - [Maven Release (`maven-release.yml`)](#maven-release-maven-releaseyml)
  - [Maven Snapshot (`maven-snapshot.yml`)](#maven-snapshot-maven-snapshotyml)
  - [Gradle Snapshot (`gradle-snapshot.yml`)](#gradle-snapshot-gradle-snapshotyml)
  - [Gradle Release (`gradle-release.yml`)](#gradle-release-gradle-releaseyml)
  - [SBT Snapshot (`sbt-snapshot.yml`)](#sbt-snapshot-sbt-snapshotyml)
  - [SBT Release (`sbt-release.yml`)](#sbt-release-sbt-releaseyml)
  - [Maven Set Version (`maven-set-version.yml`)](#maven-set-version-maven-set-versionyml)
  - [Jib Image Updater (`maven-jib-image-updater.yml`)](#jib-image-updater-maven-jib-image-updateryml)
  - [Validate GitHub Action (`validate-gh-action.yml`)](#validate-github-action-validate-gh-actionyml)
  - [Usage Example](#usage-example)
- [Available Actions](#available-actions)
  - [Maven Build (`maven-build/action.yml`)](#maven-build-maven-buildactionyml)
  - [Gradle Build (`gradle-build/action.yml`)](#gradle-build-gradle-buildactionyml)
  - [NPM Build (`npm-build/action.yml`)](#npm-build-npm-buildactionyml)
  - [SBT Build (`sbt-build/action.yml`)](#sbt-build-sbt-buildactionyml)
  - [Mend (`mend/action.yml`)](#mend-mendactionyml)
- [Misc](#misc)
  - [Dependabot](#dependabot)
  - [GitHub Releases](#github-releases)
  - [GitHub Action validations](#github-action-validations)

<!-- END doctoc -->

# Introduction

This repository is used to store GitHub Action workflows (and other stuff) that we'll re-use in other PNC repositories

These workflows are designed for Maven-based Java projects and can be included
in other repositories using the `workflow_call` mechanism.

# Available Workflows

## Maven CI (`maven-ci.yml`)
Standard Continuous Integration workflow for Maven projects that we use to test
PRs. For some of the workflows, we can also further customize it by specifying
the Java version etc. It is possible to use this within a matrix job.

- **Tasks**: Checkout code, set up Java, set up Maven, run build command, check for code formatting errors, and optionally push build artifact (which is used by Maven Mend workflow).
- **Inputs**: The following inputs are available to be overridden
  * java_version (default: `21`)
  * build_command (default: `mvn -B -V clean install`)
  * fetch_all_commits (default: `false`)
  * maven_version (default: `3.9.15`)
  * upload_artifacts (default: `false`)
  * pre_pull_docker_images (default: empty, opt-in): comma-separated list of Docker images (e.g. `quay.io/keycloak/keycloak:21.1.0,redis:7.2`) to `docker pull` in the background right after checkout, so the download overlaps with Java/Maven setup and the build instead of Testcontainers pulling them lazily and serially. No images are cached and no registry login is performed (public images only). A failed pull is harmless: the image is then pulled on demand as usual. As the pulls are detached, a `Report Docker pre-pull results` step after the build prints one line per image (✅ with the time taken), and a warning plus the full pull log for any pull that failed or was still running
- **Permissions**: `contents: read`

<details>
<summary>Here is an example of using this in a matrix job</summary>

```yaml
    strategy:
      fail-fast: false
      matrix:
        maven-version: [3.3.9, 3.5.4, 3.6.3, 3.8.7, 3.9.0, 3.9.8]
        java-version: ['11']
        # Use include to add a specific Maven/JDK combination
        include:
          - maven-version: 3.9.11
            java-version: '17'
          - maven-version: 3.9.15
            java-version: '17'
    uses: project-ncl/shared-github-actions/.github/workflows/maven-ci.yml@ef31e53140344cac0421b7211cc0940182409106 # v0.0.16
    with:
      build_command: "mvn -B -V clean install -Prun-its"
      java_version: ${{ matrix.java-version }}
      maven_version: ${{ matrix.maven-version }}
```
</details>

## Gradle CI (`gradle-ci.yml`)
Standard CI workflow for Gradle projects.

- **Tasks**: Checkout code, set up Java, set up Gradle, run build command, optionally run coverage tests, and optionally push build artifact (which is used by Mend workflow). Can also run optional pre-build script.
- **Inputs**: The following inputs are available to be overridden
  * java_version (default: `17`)
  * gradle_version (default `wrapper`)
  * build_args
  * pre_build_script
  * fetch_all_commits (default: `false`)
  * upload_coverage (default: `false`)
  * coverage_files (report files to upload)
  * upload_artifacts (default: `false`)
- **Permissions**: `contents: read`

## SBT CI (`sbt-ci.yml`)
Standard CI workflow for Scala/SBT projects.

- **Tasks**: Checkout code, set up Java, set up SBT, run build command, and optionally push build artifact (which is used by Mend workflow).
- **Inputs**: The following inputs are available to be overridden
  * java_version (default: `8`)
  * build_args
  * resolvers (contents of SBT resolves file)
  * fetch_all_commits (default: `false`)
  * upload_artifacts (default: `false`)
- **Permissions**: `contents: read`

## NPM CI (`npm-ci.yml`)
Standard CI workflow for NPM projects.

- **Tasks**: Checkout code, set up Node.js, set up NPM, run build command, optionally run tests, optionally check for code formatting errors, and optionally push build artifact (which is used by Mend workflow).
- **Permissions**: `contents: read`

## Mend CI (`mend-ci.yml`)
Workflow to run Mend analysis, both SCA (Software Composition Analysiss) and SAST (Static Application Security Testing), on Maven projects. Because it has to have access to secrets in the organization or repository, on Pull Requests, it is meant to run `on: workflow_run`.

It depends on some build workflow with `upload_artifact` set to `true`, and before analysis, downloads an build artifact.

If `pr_feedback` is `false`, it downloads the build artifact, and runs the Mend analysis. This is meant for cronjob schedule, and push to main workflow runs.

Workflows run in the context of the PR from a fork do not have access to the secrets. It is meant to be executed `on: workflow_run` - this way, the Mend workflow is run in the context of the base repository. `pr_feedback` should be set to `true` and `triggering_run_id` set to ID of a triggering workflow. It downloads saved PR metadata and build artifact, sets check-run on the PR, runs the Mend analysis, and posts PR comment.

To exclude paths from the SCA/SAST scan, specify `SCA_EXCLUDES` and/or `SAST_EXCLUDES` values, in the comma-separated paths format: `'dir1/**,dir2/file.txt'`.

To exclude configurations from the SCA scan, specify `SCA_EXCLUDE_CONFIGURATIONS`, in the comma-separated format: `'test*,compileOnly'`.

`project_name` **must** be set by the caller (format: <organisation>/<project_name>).

When calling this workflow from a `workflow_run` trigger, the calling job **must** set `cache-mode: none` (the Mend scan does not use the Actions cache). `workflow_run` is a low-trust trigger for the cache, and actionlint (`cache-call-unrestricted`) rejects a reusable workflow call that has no explicit cache limit.

<details>
<summary>Example of push to main and cronjob usage</summary>

```yaml
name: Mend CLI scan for Maven

on:
  push:
    branches:
      - main
  schedule:
    - cron: "0 22 * * 0"

permissions:
  contents: read
  actions: read
  checks: write
  pull-requests: write
  security-events: write

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<sha>
      - uses: project-ncl/shared-github-actions/.github/actions/maven-build@<sha>
      - uses: actions/upload-artifact@<sha>
        with:
          name: pr-build
          path: .

  call-maven-mend-ci:
    needs: build
    uses: project-ncl/shared-github-actions/.github/workflows/mend-ci.yml@<sha>
    with:
      SCA: true
      SAST: true
    secrets:
      MEND_URL: ${{ secrets.MEND_URL }}
      MEND_USER_KEY: ${{ secrets.MEND_USER_KEY }}
      MEND_EMAIL: ${{ secrets.MEND_EMAIL }}
      MEND_ORGNAME: ${{ secrets.MEND_ORGNAME }}
      MEND_PRODUCTNAME: ${{ secrets.MEND_PRODUCTNAME }}
```
</details>

<details>
<summary>Example of PR usage</summary>

```yaml
name: Java CI with Maven

on:
  pull_request:

permissions:
  contents: read

jobs:
  build:
    uses: project-ncl/shared-github-actions/.github/workflows/maven-ci.yml@<sha>
    with:
      upload_artifacts: true
```

```yaml
name: Mend CLI scan for Maven PR

on:
  workflow_run:
    workflows: ["Java CI with Maven"]
    types: [completed]

permissions:
  contents: read
  actions: read
  checks: write
  pull-requests: write
  security-events: write

concurrency:
  group: mend-scan-${{ github.event.workflow_run.pull_requests[0].number || github.event.workflow_run.head_sha }}
  cancel-in-progress: true

jobs:
  scan:
    if: github.event.workflow_run.conclusion == 'success' && github.event.workflow_run.event == 'pull_request'
    cache-mode: none
    uses: project-ncl/shared-github-actions/.github/workflows/mend-ci.yml@<sha>
    with:
      SCA: true
      SAST: true
      triggering_run_id: ${{ github.event.workflow_run.id }}
      pr_feedback: true
    secrets:
      MEND_URL: ${{ secrets.MEND_URL }}
      MEND_USER_KEY: ${{ secrets.MEND_USER_KEY }}
      MEND_EMAIL: ${{ secrets.MEND_EMAIL }}
      MEND_ORGNAME: ${{ secrets.MEND_ORGNAME }}
      MEND_PRODUCTNAME: ${{ secrets.MEND_PRODUCTNAME }}
```
</details>

## Maven Release (`maven-release.yml`)
Workflow for performing a release to Maven Central (Sonatype). This can be manually run by going to the GitHub Actions tab and selecting the workflow.

Releases <= v0.0.24 are compatible with `jboss-parent` <= v53. v0.0.25 upward require `jboss-parent` v54+.

- **Tasks**: Configures Git, sets up Java and GPG, performs `release:prepare`
  and `release:perform`, and pushes changes/tags back to the repository. The
  next version is set by bumping the patch version by 1 and putting the
  `-SNAPSHOT` suffix.
- **Inputs**: The following inputs are available to be overridden
  * ref_to_release (default: `''`)
  * java_version (default: `21`)
  * release_command (default `mvn -B -V release:prepare release:perform -DlocalCheckout=true -DpushChanges=false`)
  * jboss_parent_override: This is used to override variables from the jboss-parent (default `-Dcentral.serverId=central-publisher -Dcentral.autoPublish=false -DreleaseProfile=central-release -DsignTag=false`)
- **Permissions**: `contents: write`

Note that the `jboss-parent` overrides the release-plugin `tagNameFormat` to use `@{project.version}`. To revert to the default format add the following to the calling projects properties: `<tagNameFormat>@{project.artifactId}-@{project.version}</tagNameFormat>`

## Maven Snapshot (`maven-snapshot.yml`)
Workflow for deploying snapshot versions to Maven Central. Gated to the upstream repo so forks don't attempt to publish

Releases <= v0.0.24 are compatible with `jboss-parent` <= v53. v0.0.25 upward require `jboss-parent` v54+.

- **Tasks**: Deploy our SNAPSHOT version of our project to Maven Central
  Optionally builds and pushes a Quarkus Jib image to Quay.io.
- **Inputs**: The following inputs are available to be overridden
  * project_name :  **Must** be set by the caller (format: <organisation>/<project_name>).
  * java_version (default: `21`)
  * snapshot_deploy_command (default `mvn -B -V deploy`)
  * fetch_all_commits (default: `false`)
  * quarkus_jib_image ( default: `false`)
  * jboss_parent_override: This is used to override variables from the jboss-parent (default `-Dcentral.serverId=central-publisher -Pcentral-release -Dgpg.skip`)
- **Permissions**: `none`

## Gradle Snapshot (`gradle-snapshot.yml`)

Workflow for deploying snapshot versions to Gradle Central, similar to its Maven counterpart. Gated to the upstream repo so forks don't attempt to publish.

## Gradle Release (`gradle-release.yml`)

Workflow for releasing a Gradle project to Maven Central (Sonatype Central Portal). Gated to the upstream repo so forks cannot accidentally publish.

**Prerequisites**: The calling project must apply [`io.github.simonhauck.release`](https://github.com/simonhauck/gradle-release-plugin)
and configure [`com.gradleup.nmcp.settings`](https://gradleup.com/nmcp/) with credentials read from `MAVEN_USERNAME` / `MAVEN_PASSWORD`
environment variables. The publish task must also be wired into the Gradle release graph (see below).

- **Tasks**: Checkout code, configure Git, set up Java and Gradle, set HTTPS token on `origin`, run
  `./gradlew release` (which commits the release version, tags it, runs
  `publishAggregationToCentralPortal` via caller-configured task dependency, commits the post-release
  snapshot version, and pushes everything), then creates the GitHub Release.
- **Inputs**: The following inputs are available to be overridden
  * `additional_release_args` (default: `''`): Extra Gradle args appended to the release command, e.g. `-Prelease=true`
  * `ref_to_release` (default: `''`): Branch or commit to release
  * `java_version` (default: `17`)
  * `release_args` (default: `release`)
- **Secrets**: `SONATYPE_USERNAME`, `SONATYPE_PASSWORD`, `GPG_PRIVATE_KEY`, `GPG_PASSPHRASE`.
  Optional: `GRADLE_PUBLISH_KEY`, `GRADLE_PUBLISH_SECRET` — [Gradle Plugin Portal](https://plugins.gradle.org/docs/publish-plugin)
  API key/secret, exposed to the Gradle build as environment variables of the same name (read automatically by
  the `com.gradle.plugin-publish` plugin's `publishPlugins` task). Only needed when releasing a Gradle plugin.
- **Permissions**: `contents: write`

**Required configuration in the calling project**:

```kotlin
// settings.gradle.kts
plugins {
    id("com.gradleup.nmcp.settings") version "<latest>"
}

nmcpSettings {
    centralPortal {
        username = System.getenv("MAVEN_USERNAME")
        password = System.getenv("MAVEN_PASSWORD")
        publishingType = "USER_MANAGED"
    }
}
```

```kotlin
// build.gradle.kts
plugins {
    id("io.github.simonhauck.release") version "<latest>"
}

signing {
    useInMemoryPgpKeys(
        System.getenv("GPG_SIGNING_KEY"),
        System.getenv("GPG_SIGNING_PASSWORD")
    )
    sign(publishing.publications)
}

// Wire publishAggregationToCentralPortal into the release task graph.
// This ensures it runs after pushRelease but before the post-release snapshot
// commit is written. If publishing fails the build stops; no snapshot bump is committed.
tasks.named("writePostReleaseVersion") {
    dependsOn("publishAggregationToCentralPortal")
}
```

<details>
<summary>Example caller workflow</summary>

```yaml
name: Gradle Release

on:
  workflow_dispatch:
    inputs:
      release_type:
        description: '[Optional] Semver component to bump: major, minor, patch. Default: minor'
        required: false
        type: string
        default: 'minor'

jobs:
  call-gradle-release:
    permissions:
      contents: write
    uses: project-ncl/shared-github-actions/.github/workflows/gradle-release.yml@<sha> # <tag>
    with:
      release_type: ${{ inputs.release_type }}
      # additional_release_args: '-Prelease=true'  # uncomment if your build requires it
    secrets:
      SONATYPE_USERNAME: ${{ secrets.SONATYPE_USERNAME }}
      SONATYPE_PASSWORD: ${{ secrets.SONATYPE_PASSWORD }}
      GPG_PRIVATE_KEY: ${{ secrets.GPG_PRIVATE_KEY }}
      GPG_PASSPHRASE: ${{ secrets.GPG_PASSPHRASE }}
      # GRADLE_PUBLISH_KEY: ${{ secrets.GRADLE_PUBLISH_KEY }}        # only when publishing a Gradle plugin
      # GRADLE_PUBLISH_SECRET: ${{ secrets.GRADLE_PUBLISH_SECRET }}  # only when publishing a Gradle plugin
```

</details>

## SBT Snapshot (`sbt-snapshot.yml`)

Workflow for deploying snapshot versions to Sonatype Nexus, similar to its Maven counterpart. Gated to the upstream repo so forks don't attempt to publish.

The workflow writes `~/.sbt/.credentials` (mode 600) for SBT to authenticate against the snapshot repository, and always
removes it again in a final `if: always()` step. This matters because `actions/setup-java` with `cache: sbt` archives the
whole `~/.sbt` directory when the job ends successfully, and a cache entry written on the default branch can be restored by
any later run, pull requests included.

## SBT Release (`sbt-release.yml`)

Workflow for releasing an SBT project to Maven Central (Sonatype Central Portal). Gated to the upstream repo so forks cannot accidentally publish.

**Prerequisites**: The calling project must use sbt 1.11 or later (for `localStaging` and `sonaRelease`), and apply
[`sbt-release`](https://github.com/sbt/sbt-release) and [`sbt-pgp`](https://github.com/sbt/sbt-pgp), with the version
in `version.sbt` (the file updated by `sbt-release`).

- **Tasks**: Checkout code, configure Git, set up Java (importing the GPG key, restoring but never saving the
  dependency cache) and SBT, configure the resolvers and `~/.sbt/.credentials` (mode 600) for `central.sonatype.com`, set
  HTTPS token on `origin`, run `sbt "release with-defaults"` (which, with the release process below, commits the release
  version, tags it, publishes the signed artifacts to the Central Portal, commits the next snapshot version, and pushes
  everything), remove `~/.sbt/.credentials` again, then creates the GitHub Release.
- **Inputs**: The following inputs are available to be overridden
  * `project_name` (required): Name in `<organisation>/<project_name>` format, the job only runs in that repository
  * `ref_to_release` (default: `''`): Branch to release (a branch, so that `sbt-release` can push to it)
  * `release_version` (default: `''`): Version to release, passed as `release-version`
  * `next_version` (default: `''`): Next snapshot version, passed as `next-version`
  * `additional_release_args` (default: `''`): Extra `sbt-release` arguments, e.g. `skip-tests`
  * `java_version` (default: `8`)
  * `resolvers` (default: same as `sbt-ci.yml`)
- **Secrets**: `SONATYPE_USERNAME`, `SONATYPE_PASSWORD`, `GPG_PRIVATE_KEY`, `GPG_PASSPHRASE`
- **Permissions**: `contents: write`

`sbt-release` pushes the release and next-version commits, and the tag, with `GITHUB_TOKEN`: the release fails at the
very end, after publishing to Maven Central, if branch protection doesn't allow `github-actions[bot]` to push to the
released branch. A second release of the same ref is queued, not cancelled, so that a run is never stopped midway.

**Required configuration in the calling project**:

```scala
// project/plugins.sbt
addSbtPlugin("com.github.sbt" % "sbt-pgp" % "<latest>")
addSbtPlugin("com.github.sbt" % "sbt-release" % "<latest>")
```

```scala
// build.sbt
ThisBuild / publishTo := {
  if (isSnapshot.value) Some("Sonatype Nexus Repository Manager" at "https://central.sonatype.com/repository/maven-snapshots/")
  else localStaging.value
}
ThisBuild / credentials += Credentials(Path.userHome / ".sbt" / ".credentials")
// plus the metadata required by Maven Central: description, homepage, licenses, scmInfo, developers

releaseProcess := {
  import sbtrelease.ReleaseStateTransformations._
  Seq[ReleaseStep](
    checkSnapshotDependencies,
    inquireVersions,
    runClean,
    runTest,
    setReleaseVersion,
    commitReleaseVersion, // its check, run before any step, aborts on uncommitted changes
    tagRelease,
    releaseStepCommand("publishSigned"),
    releaseStepCommand("sonaRelease"),
    setNextVersion,
    commitNextVersion,
    pushChanges
  )
}
```

<details>
<summary>Example caller workflow</summary>

```yaml
name: SBT Release

on:
  workflow_dispatch:
    inputs:
      release_version:
        description: '[Optional] Version to release. Default: the version in version.sbt without -SNAPSHOT'
        required: false
        type: string
        default: ''

jobs:
  call-sbt-release:
    permissions:
      contents: write
    uses: project-ncl/shared-github-actions/.github/workflows/sbt-release.yml@<sha> # <tag>
    with:
      project_name: 'project-ncl/<project>'
      release_version: ${{ inputs.release_version }}
    secrets:
      SONATYPE_USERNAME: ${{ secrets.SONATYPE_USERNAME }}
      SONATYPE_PASSWORD: ${{ secrets.SONATYPE_PASSWORD }}
      GPG_PRIVATE_KEY: ${{ secrets.GPG_PRIVATE_KEY }}
      GPG_PASSPHRASE: ${{ secrets.GPG_PASSPHRASE }}
```

</details>

## Maven Set Version (`maven-set-version.yml`)
Workflow to update the version in a Maven `pom.xml`. This can be manually run by going to the GitHub Actions tab and selecting the workflow.

- **Tasks**: Updates the version using `versions:set` and commits/pushes the change.
- **Permissions**: `contents: write`

This workflow should be manually called and an example of that may be seen [here](https://github.com/project-ncl/environment-driver/blob/main/.github/workflows/maven-set-version.yml). Its recommended that `on.workflow_dispatch` is used so the user can enter the appropriate values e.g.
```
on:
  workflow_dispatch: # Manual trigger
    inputs:
      new_version:
        description: '[Required] Version to set'
        required: true
        type: string
...
jobs:
    call-maven-set-version-job:
      permissions:
        contents: write # needed to push commit and tag back to the repository
      uses: project-ncl/shared-github-actions/.github/workflows/maven-set-version.yml@504efc82df7d4f73e3bd2b67bec31bcd532ed9e4 # v0.0.14
      with:
        new_version: ${{ inputs.new_version }}
```


## Jib Image Updater (`maven-jib-image-updater.yml`)

This workflow looks inside your root pom.xml for property
`quarkus.jib.base-jvm-image` with format `<image>:<version>@<digest>` and
creates a PR to update it to the latest image if available.

This workflow can then be added to individual repositories and run as a
cronjob to check for new versions of images.

- **Tasks**: Check for updated Jib base JVM container image tags/digests and open/update a PR.
- **Secrets**:
  * `PNC_APP_CLIENT_ID` (**required**): GitHub App client ID for `pnc-pr-automation`.
  * `PNC_APP_PRIVATE_KEY` (**required**): GitHub App private key PEM for `pnc-pr-automation`.
- **Permissions**: `contents: read`

```yaml
name: Update Jib Base Image

on:
  schedule:
    # Run weekly on Mondays at 9:00 AM UTC
    - cron: '0 9 * * 1'
  workflow_dispatch: # Allow manual trigger

permissions: {}

jobs:
  update-jib-image:
    permissions:
      contents: read
    uses: project-ncl/shared-github-actions/.github/workflows/maven-jib-image-updater.yml@<sha> # <tag>
    secrets:
      PNC_APP_CLIENT_ID: ${{ secrets.PNC_APP_CLIENT_ID }}
      PNC_APP_PRIVATE_KEY: ${{ secrets.PNC_APP_PRIVATE_KEY }}
```


## Validate GitHub Action (`validate-gh-action.yml`)
Workflow used to lint and validate GitHub Actions using `actionlint` and
`zizmor`. This is used in this repository's `validate.yml` to run for PRs.

- **Permissions**: `none`

## Usage Example

To use one of these workflows in your repository, add a new workflow file
(e.g., `.github/workflows/ci.yml`) and reference the shared workflow:

```yaml
name: Run PR test

on:
  pull_request:
    branches: [ * ]

jobs:
  build:
    uses: project-ncl/shared-github-actions/.github/workflows/maven-ci.yml@<sha> # <tag>
    with:
      # if you want to customize the java_version
      java_version: '17'
```

A GitHub repository example using those workflows can be found
(here)[https://github.com/project-ncl/environment-driver/tree/main/.github/workflows]

# Available Actions

## Maven Build (`maven-build/action.yml`)

Sets up Java, sets up Maven, and runs build command.

## Gradle Build (`gradle-build/action.yml`)

Sets up Java, sets up Gradle, and runs build command.

## NPM Build (`npm-build/action.yml`)

Sets up Node.js, sets up NPM, and runs build command.

## SBT Build (`sbt-build/action.yml`)

Sets up Java, sets up SBT, and runs build command.

The optional `cache_read_only` input (default `"false"`) restores the dependency cache without saving it. Pass `"true"`
from any job that holds publishing credentials.

## Mend (`mend/action.yml`)

Downloads and installs Mend CLI, runs Mend SCA scan (if enabled), and runs Mend SAST scan (if enabled). Publishes artifacts of results of SCA/SAST scans.

Also has a `TAGS` property to associate Mend scan run with some data (e.g. branch name, PR number, etc.) - which is then visible in the Mend UI.

# Misc

## Dependabot

A sample dependabot file in `.github/dependabot.yml` is available that is both used in this repository and may be copied to other ProjectNCL repositories. It configures the `github-actions` ecosystem, including one group (`shared-github-actions`) so that a release of this repository produces a single PR per consumer repository.

Package ecosystems are separate fragment files next to it: `.github/dependabot-maven.yml`, `.github/dependabot-gradle.yml` and `.github/dependabot-sbt.yml`. Dependabot does not read them. Each is a complete `version: 2` file with a single `updates` item. To use one in a new repository, either copy its item under `updates:` in the repository's `dependabot.yml`, or merge the files (`yq` v4, mikefarah):

```sh
yq ea '. as $i ireduce ({}; . *+ $i)' .github/dependabot.yml .github/dependabot-maven.yml > /path/to/repo/.github/dependabot.yml
```

The commented-out ecosystem blocks in `dependabot.yml` can still be uncommented by hand instead.

`dependabot-maven.yml` also ignores `semver-major` updates of the four Quarkus BOM and Maven plugin coordinates (`io.quarkus.platform:*` and `io.quarkus:*`), to stay on Quarkus 3.x until we migrate. Minor, patch and security updates still flow.

Existing repositories are updated with `sync-dependabot.sh` in [`dev-tooling`](https://github.com/project-ncl/dev-tooling). It merges the managed content into each repository's own `dependabot.yml` (or `.yaml`): it adds the `groups`, `cooldown` and `ignore` items, never adds or removes `updates` entries (except a missing `github-actions` entry), and never edits existing `ignore` items. A repository opts out of an ecosystem by adding a comment to its `dependabot.yml`, for example `# shared-sync: skip maven`. This skips the whole ecosystem, including its cooldown. Skipping a single key is not supported.

## GitHub Releases
A sample `.github/release.yml` configuration file from the [GitHub documentation](https://docs.github.com/en/repositories/releasing-projects-on-github/automatically-generated-release-notes#configuring-automatically-generated-release-notes) has been added that may be copied to other ProjectNCL repositories.

## GitHub Action validations
We use (zizmor)[https://docs.zizmor.sh/] and
[actionlint](https://github.com/kjanat/actionlint), a maintained fork of
[rhysd/actionlint](https://github.com/rhysd/actionlint) that supports the `$/` syntax, to validate that our GitHub
Actions are secure.

One of the requirements is to explicitly define a permissions key to specify
the level of access that the injected `GITHUB_TOKEN` should have.

For workflows that do not require to `git push` any changes, we set an empty
permissions field:
```
permissions: {}
```

and for those that do:
```
permissions:
  contents: write
```
For example, `maven-release.yml` requires to `git push` changes back to the
repository and needs those permissions.

Note that the final workflow should also specify the same permissions as the
shared workflow being used.
