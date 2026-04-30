# runbook

---
## Purpose

This project has the primary purpose of giving me a CLI tool to create incident reports and store working configurations for my homelab. As my projects have grown larger, I have had a greater need to refer back to old fixes or working configs. Often, when faced with a new install or issue, I have either not recorded my past fixes or configs at all or the code or settings I need are stored in a random folder on my server or, worse yet, on some note I scrawled on an old envelope and shoved into a pile on my desk.

I have been reading The Phoenix Project by Gene Kim, George Spafford, and Kevin Behr and the principle that stood out most to me was logging my knowledge. I shouldn't need to fight through the same problem more than once just because I don't remember how I had fixed it in the past. Since I was refreshing myself on Python, learning Neovim, and looking for a project this baby was born.

The program operates entirely in the CLI. Since I am usually working in the CLI anyway, I thought this would make the process easier to access and therefore more likely that I would use it. I have created an alias so I can call the program quickly, again because the more accessible it is the more likely I am to keep up with it.

---
## Create Files

Currently, the program allows users to create two kinds of files. All the functions are available from the main menu. To write a config or incident report, the program walks the user through a series of questions, formats the data, allows the user to approve, then both writes the entry as a .txt file and lists the entry in the json database. Below is an example of the list of questions for recording an incident response. 

### Incident Report Fields

- **Title:** Enter a title for this incident report
- **Host:** Which machine(s) did the incident impact?
- **OS/Distro:** What operating system(s) did the incident occur on?
- **Tags:** Enter tags for future searching, separated with a space
- **Symptoms:** What symptoms alerted you to the incident?
- **Root Cause:** What did the symptoms indicate was the root cause of the incident?
- **Steps Taken:** Write out the exact steps you have taken while addressing the incident
- **Status:** Do you consider this incident resolved, worked around, or still open?
- **References:** What references did you use to address the issue?

### Sample Formatted Report

```
Doom Eternal VRAM Exhaustion on Second Monitor
2026-04-29 14:32:01

Status: Resolved
Host: garuda-desktop
OS or Distro: Garuda Linux (KDE Plasma/Wayland)
Symptoms: Game crashes immediately on launch with VRAM exhaustion error
Root Cause: Second monitor keeping VRAM allocated, leaving insufficient memory for game
Steps Taken: Disabled second monitor before launching, confirmed VRAM available, launched game successfully
References: https://github.com/doitsujin/dxvk/issues/1234
```
---
## Read Files

There are two options for reading the files. From the main menu, you can choose to search by tag or to view a full list of all the entries. If you choose to search by tag, it will ask for tag(s) and return all filenames with any of the searched tags. If you choose to view all the files, it just returns all the filenames. The program then moves to another function that lists all the filenames in a numbered list. You can choose a file, which it will print for you to read.

---
## Future Plans or Works in Progress

1. **Gitea Integration** - I would like to have the program automatically pull from my homelab Gitea instance before writing new entries and then push after the entries are written (may even have it try to connect to my Tailscale through an alias if it can't reach Gitea since it is not online.

2. **Search Other Files** - I have added a config folder to store things like mikroTik backups, scripts I have found useful, or configs I like that arent stored on Gitea. I would like to be able to look at those filenames from the program and read them.

3. **Copy Files Into the Project?** - It would be nice to make copies of things I want from my current computer instead of having to leave the program to move them in. Would this be faster than just using the CLI? May not be worth my time...
