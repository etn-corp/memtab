Feature: Creating Visualizations
    As a developer
    I want to create visualizations from the memtab output
    So that I can quickly diagnose and describe embedded binaries.

    Scenario: Generating Visuals from Memtab Output
        Given a memtab JSON file
        When I run the memtab visualizer tool with a report specified
        Then I should see a visualization generated from the memtab output

    Scenario: Listing Available Report Formats from memtabviz
        When I run the memtab visualizer tool with the list-reports flag
        Then I should see a list of available report formats

    Scenario: Listing Available Report Formats from memtab
        When I run the memtab tool with the list-reports flag
        Then I should see a list of available report formats

    Scenario: Discovering installed report plugins
        Given an installed report plugin
        When I discover installed report plugins twice
        Then the plugin instance and its distribution should be registered once

    Scenario Outline: Parsing repeated report options
        Given a memtab JSON file
        And an installed report plugin
        When I run <command> with repeated report options
        Then the plugin should receive each requested report filename

        Examples:
            | command   |
            | memtab    |
            | memtabviz |
