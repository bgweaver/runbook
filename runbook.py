#! python3
# runbook
# Purpose: A centralized reporting databse for my homelab and other tech related projects

import sys
from datetime import datetime
import textwrap
import json
import os
from git import Repo
from dotenv import load_dotenv
import subprocess
import time
import sqlite3
import math

# Global Constants
load_dotenv()
localPath = os.path.dirname(os.path.abspath(__file__))
entriesFolder = f'{localPath}/entries'
configFolder = f'{localPath}/config'
databaseFile = f'{localPath}/data.json'
gitRepo = f'{localPath}/.git'
repoUrl = os.getenv("REPO_ADDRESS") 
conn = sqlite3.connect(f'{localPath}/runbook.db')


# Network check functions
def accessTailscale():
    try:
        subprocess.run(os.getenv("UPCOMMAND", ""), timeout=15)
        return True
    except:
        return False

def disconnectTailscale():
    try:
        subprocess.run(os.getenv("DOWNCOMMAND", ""), timeout=15)
        return True
    except:
        return False

# Git functions
def gitPull():
    try:
        repo = Repo(localPath)
        repo.remotes.origin.pull(kill_after_timeout=15)
        return True
    except:
        return False 

def gitPush():
    commitMessage = ((datetime.now()).strftime('%Y%m%d%H%M%S')) 
    try:
        repo = Repo(localPath)
        repo.git.add(update=True)
        repo.index.commit(commitMessage)
        origin = repo.remote(name='origin')
        origin.push(kill_after_timeout=5)
    except:
        print('Some error occured while pushing the code.')

# Startup Functions
def initiate():
    createTables()
    if not os.path.exists(databaseFile):
        with open(databaseFile, 'w') as file:
            file.write("{}")
    os.makedirs(entriesFolder, exist_ok=True)
    if not os.path.exists(gitRepo):
       repo = Repo.init(localPath)
       repo.create_remote('origin', repoUrl)
    return gitPull()

def createTables():
    createDeviceTable = '''
    CREATE TABLE IF NOT EXISTS devices(
                                        id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, --Primary Key
                                        hostname TEXT,
                                        mac TEXT,
                                        vendor TEXT,
                                        ip TEXT,
                                        vlan TEXT,
                                        os TEXT,
                                        location TEXT,
                                        notes TEXT,
                                        confidence INTEGER,
                                        addedAt TEXT 

                                        ) STRICT;
                                                                                                     '''
    cursor = conn.cursor()
    cursor.execute(createDeviceTable)
    conn.commit()

      
# Writing files
def writeFile(fileTitle, fileText):
    with open(f"{entriesFolder}/{fileTitle}.txt", "w") as file:
        file.write(fileText)

def updateSearchDatabase(fileTitle, tags, entryType, entryTime):
    with open(databaseFile, 'r') as file:
        data = json.load(file)
    data[fileTitle] = {'tags': tags, 'type': entryType, 'date': entryTime}
    with open(databaseFile, 'w') as file:
        json.dump(data, file)

# Search and read
def paginate(items, pageSize, pageNumber):
    startIndex = (pageNumber - 1) * pageSize
    endIndex = startIndex + pageSize
    return items[startIndex:endIndex]

def tagSearch():
    while True:
        results = []
        queries = ((input('Enter search terms seperated by spaces.\n')).lower()).split()
        with open(databaseFile, 'r') as database:
            data = json.load(database)
        for query in queries:
            for file in data:
                for tag in data[file]['tags']:
                    if tag == query:
                        if data[file] not in results:
                            results.append(file)
        if results == []:
            print('No files were found that match the query')
        else:
            viewFiles(results)
        continueSearch = (input('Would you like to search again? (Y)es or (N)o?: ')).lower()
        if continueSearch == 'y':
            continue
        else:
            break

def viewFiles(results):
    while True:
        for number, result in enumerate(results):
            print(f'{number+1}. {result}')
        viewChoice = input('Which file would you like to view? Enter a number or (q)uit: ')
        if viewChoice == 'q':
            break
        try:
            viewChoice = int(viewChoice)
            if viewChoice in range(1, len(results)+1):
                with open(f"{entriesFolder}/{results[viewChoice-1]}.txt", 'r') as file:
                    print()
                    print(file.read())
                    print()
            else:
                print('Please make a valid selection.')
        except ValueError:
            print('Please enter a number:')
        continueView = (input('Would you like to view another file? (Y)es or (N)o?: ')).lower()
        if continueView == 'y':
            continue
        else:
            break

def viewAllFiles():
    results = []
    with open(databaseFile, 'r') as database:
        data = json.load(database)
    for file in data:
        results.append(file)
    if results == []:
        print('No files found in the database.')
    else:
        viewFiles(results)

def viewDatabaseFiles():
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM devices')
    rows = cursor.fetchall()
    currentPage = 1
    totalDevices = len(rows)
    perPage = 5
    totalPages = math.ceil(totalDevices / perPage)
    while True:
        currentDisplay = paginate(rows, perPage, currentPage)
        for i in currentDisplay:
            print(f'{i[0]}. {i[1]}: {i[4]}')
        print(f'\nCurrent Page: {currentPage}/{totalPages}\n')
        userSelection = input('(N)ext page, (p)revious page, (e)xamine device, or (q)uit?\n')
        if userSelection.lower() == "n":
            os.system('clear')
            if currentPage < totalPages:
                currentPage += 1
        elif userSelection.lower() == "p":
             os.system('clear')
             if currentPage >1:
                 currentPage -= 1
        elif userSelection.lower() == "e":       
            deviceSelection =int(input('\nWhich device would you like to view?\n'))
            if deviceSelection in range (1,totalDevices+1):
                os.system('clear')
                cursor.execute('SELECT * FROM devices WHERE id = ?', (deviceSelection,))
                row = cursor.fetchone()
                print(f'''
ID:         {row[0]}
Hostname:   {row[1]}
MAC:        {row[2]}
Vendor:     {row[3]}
IP:         {row[4]}
VLAN:       {row[5]}
OS:         {row[6]}
Location:   {row[7]}
Notes:      {row[8]}
Confidence: {row[9]}/10
Added:      {row[10]}
''')
                examineSelection = input('\nWould you like to (e)dit or (r)eturn?')
               #if examineSelection.lower() == 'e':
                   # while True:

        elif userSelection.lower() == "q":       
             break
        else:
            break

#Entry types
def describeConfig():
    while True:
        title = input('Enter a title for this configuration:\n')
        print()
        host = input('Which machine are you working on?:\n')
        print()
        osOrDistro = input('What operating system are you working on?:\n')
        print()
        tags = (input('Enter tags for future searching, seperated with a space:\n')).split()
        print()
        context = input('Why is this configuration necessary?:\n')
        print()
        config = input('Describe the configuraion:\n')
        print()
        dependencies = input('List any necessary dependencies:\n')
        print()
        references = input('What references did you use to address the issue?: \n')
        print()
        currentTime = datetime.now()
        fileTitle = f"{title.replace(' ', '_')}{currentTime.strftime('%Y%m%d%H%M%S')}"
        fileText = textwrap.dedent(f'''{title}
        {currentTime}

        Host: {host}
        OS or Distro: {osOrDistro}
        Configuration Purpose: {context}
        Dependencies: {dependencies}
        
        Configuration: {config}        

        References: {references}''').lstrip()

        print('Your entry will look like this:\n')
        print(fileText)
        print()
        acceptWrite = (input('Would you like to (w)rite this file, (s)tart over, or (q)uit?: ')).lower()
        if acceptWrite == 'w':
            writeFile(fileTitle, fileText)
            updateSearchDatabase(fileTitle, tags, 'config', currentTime.isoformat())
            print('File written successfully.\n')
            gitPush()
            break
        elif acceptWrite =='q':
            break
        
def incidentReport():
    while True:
        title = input('Enter a title for this incident report:\n')
        print()
        host = input('Which machine(s) did the incident impact?:\n')
        print()
        osOrDistro = input('What operating system(s) did the incident occur on?:\n') 
        print()
        tags = (input('Enter tags for future searching, seperated with a space:\n')).split()
        print()
        symptoms = input('What symptoms alerted you to the incident?:\n')
        print()
        root_cause = input('What did the symptoms indicate was the root cause of the incident?:\n')
        print()
        fix = input('Write out the exact steps you have taken while addressing the incident:\n')
        print()
        status = input('Do you consider this incident resolved, worked around, or still open?:\n')
        print()
        references = input('What references did you use to address the issue?: \n')
        print()
        currentTime = datetime.now()
        fileTitle = f"{title.replace(' ', '_')}{currentTime.strftime('%Y%m%d%H%M%S')}"
        fileText = textwrap.dedent(f'''{title}
        {currentTime}
        
        Status: {status}

        Host: {host}
        OS or Distro: {osOrDistro}
        Symptoms: {symptoms}
        Root Cause: {root_cause}

        Steps Taken: {fix}

        References: {references}''').lstrip()
       
        os.system('clear')
        print('Your entry will look like this:\n')
        print(fileText)
        print()
        acceptWrite = (input('Would you like to (w)rite this file, (s)tart over, or (q)uit?: ')).lower()
        if acceptWrite == 'w':
            writeFile(fileTitle, fileText)
            updateSearchDatabase(fileTitle, tags, 'incident', currentTime.isoformat())
            print('File written successfully.\n')
            gitPush()
            break
        elif acceptWrite =='q':
            break
        
def addDevice():
    while True:
        hostname = input('What is the hostname for this device?:\n')
        print()
        mac = input('What is the MAC address for this device?:\n')
        print()
        vendor = input('Who is the vendor for this device?:\n')
        print()
        ipAddress = input('Enter the static IP for this device. If dynamic, type "dynamic":\n')
        print()
        deviceVlan = input('What VLAN is this device associated with?: \n')
        print()
        deviceOs = input('What is the operating system for this device?:\n')
        print()
        location = input('Where is this device located?:\n')
        print()
        notes = input('Enter any notes for this device:\n')
        print()
        confidence = input('How confident are you about the identity of this device (0-10)?:\n')
        print()
        currentTime = datetime.now()
        print(f'''
Device entry will look like this:

Hostname: {hostname}
MAC: {mac}
Vendor: {vendor}
IP Address: {ipAddress}
Associated VLAN: {deviceVlan}
OS: {deviceOs}
Location: {location}
Notes {notes}
Confidence: {confidence}/10
Added: {currentTime}
              ''')
        print()
        acceptWrite = (input('Would you like to (w)rite this entry, (s)tart over, or (q)uit?: ')).lower()
        if acceptWrite == 'w':
            cursor = conn.cursor()
            cursor.execute('''INSERT INTO devices
                (hostname, mac, vendor, ip, vlan, os, location, notes, confidence, addedAt)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (hostname, mac, vendor, ipAddress, deviceVlan, deviceOs, location, notes, int(confidence), currentTime.isoformat()))
            conn.commit()
            print('Device added successfully.')
            break
        elif acceptWrite =='q':
            break
 

# Main program loop
def main():
    print("runbook is initiating...")
    print("Syncing...")
    syncedUp = initiate()
    if not syncedUp:
        print("Sync failed. Trying Tailscale...")
        tailscaleStatus = accessTailscale()
        if tailscaleStatus:
            print("Tailscale connected. Reattempting sync...")
            syncedUp = initiate()
            if not syncedUp:
                print("Sync failed. Proceeding without sync.")
                time.sleep(2)
            else:
                print("Sync successful.")
                time.sleep(2)
        else:
            print("Tailscale not connected. Proceeding without sync.")
            time.sleep(2)
    else:
        tailscaleStatus = False
    while True:
        os.system('clear')
        print('Welcome, Administrator')
        print()
        if syncedUp:
            print('Remote sync: OK')
        else:
            print('Remote sync: unavailabe')
        print()
        userAction = input('''Choose an option:
        ** Describe a (c)onfiguration
        ** Write an incident (r)eport
        ** Add a new (d)evice
        ** (S)earch for files by keywords
        ** (V)iew all files in the database
        ** (E)xplore device database
        ** Retry (g)it sync
        ** (Q)uit

        > ''')
        if userAction.lower() == 'q':
            os.system('clear')
            if tailscaleStatus:
                disconnectTailscale()
            sys.exit()
        elif userAction.lower() == 'c':
            os.system('clear')
            describeConfig()
        elif userAction.lower() == 'r':
            os.system('clear')
            incidentReport()
        elif userAction.lower() == 's':
            os.system('clear')
            tagSearch()
        elif userAction.lower() == 'v':
            os.system('clear')
            viewAllFiles()
        elif userAction.lower() == 'd':
            os.system('clear')
            addDevice()
        elif userAction.lower() == 'e':
            os.system('clear')
            viewDatabaseFiles()
        elif userAction.lower() == 'g':
            syncedUp = initiate()

if __name__ == "__main__":
    main()
