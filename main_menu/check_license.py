import hashlib
import json
from cryptography.fernet import Fernet, InvalidToken
import subprocess


def array_to_string(array):
    new_string = ""
    for element in array:
        new_string += chr(element)
    return new_string


# checkit_secret = "Checkit65911760424"[::-1].encode()
# convert strings to ascii decimal values as an array - this helps obfuscate the string after compiling
checkit_array = [52, 50, 52, 48, 54, 55, 49, 49, 57, 53, 54, 116, 105, 107, 99, 101, 104, 67]

checkit_secret = array_to_string(checkit_array).encode()

# key = b'Bu-VMdySIPreNgve8w_FU0Y-LHNvygKlHiwPlJNOr6M='

key_array = [66, 117, 45, 86, 77, 100, 121, 83, 73, 80, 114, 101, 78, 103, 118, 101, 56, 119, 95, 70, 85, 48, 89, 45,
             76, 72, 78, 118, 121, 103, 75, 108, 72, 105, 119, 80, 108, 74, 78, 79, 114, 54, 77, 61]

key = array_to_string(key_array).encode()


def get_hash(key_string):
    h = hashlib.blake2b(digest_size=64, key=checkit_secret)
    h.update(key_string.encode())
    return h.hexdigest().upper()

def get_encrypted(password):
    h = hashlib.blake2b(digest_size=64, key=checkit_secret)
    h.update(password.encode())
    h_in_hex = h.hexdigest().upper()
    return h_in_hex


def get_license_details():
    f = Fernet(key)
    # there are currently 3 primary elements we gather in licensing. machine-id, root_fs_id and product_id/UUID
    # which is really just the UUID from dmidecode System Information
    # this approach mostly limits this to linux machines and needs reconsideration if moving to a different OS.

    # Below is the machine_id
    machine_command_array = [47, 101, 116, 99, 47, 109, 97, 99, 104, 105, 110, 101, 45, 105, 100]
    machine_file = array_to_string(machine_command_array)
    # fd = open("/etc/machine-id", "r")
    # use ascii_to_string to obfuscate the command after compile
    fd = open(machine_file, "r")
    _machine_uuid = fd.read()
    _machine_uuid = _machine_uuid.strip("\n")

    # Below is the code for getting the root_fs_id
    # firstly we need to know the device that root is mounted on
    # command = "mount | grep 'on / type'"
    command_array = [109, 111, 117, 110, 116, 32, 124, 32, 103, 114, 101, 112, 32, 39, 111, 110, 32, 47, 32, 116, 121,
                     112, 101, 39]
    command = array_to_string(command_array)
    command_output = subprocess.check_output(command, shell=True).decode()
    root_device = command_output.split()[0]

    # command = "/usr/bin/sudo /sbin/blkid | grep "
    command_array = [47, 117, 115, 114, 47, 98, 105, 110, 47, 115, 117, 100, 111, 32, 47, 115, 98, 105, 110, 47, 98,
                     108, 107, 105, 100, 32, 124, 32, 103, 114, 101, 112, 32]
    # convert the array to a string then add the root device to the end to complete the command.
    command = array_to_string(command_array) + root_device
    command_output = subprocess.check_output(command, shell=True).decode()
    _root_fs_uuid = command_output.split()[1].strip("UUID=").strip("\"")

    command_array = [47, 117, 115, 114, 47, 98, 105, 110, 47, 115, 117, 100, 111, 32, 100, 109, 105, 100, 101, 99, 111,
                     100, 101, 32, 45, 115, 32, 115, 121, 115, 116, 101, 109, 45, 117, 117, 105, 100]
    command = array_to_string(command_array)
    product_uuid = subprocess.check_output(command, shell=True).decode().strip("\n")

    finger_print = (_root_fs_uuid + _machine_uuid + product_uuid)
    fingerprint_encrypted = get_encrypted(finger_print)
    mysql_password = fingerprint_encrypted[10:42][::-1]
    # adm_details = check_adm_database(mysql_password)
    # current_transaction_limit = adm_details['tx_limit']
    # current_end_date = adm_details['end_date']
    # current_camera_limit = adm_details['camera_limit']
    # current_license_key = adm_details['license_key']
    # if not current_license_key:
    #     return None, None, None, None, None

    # check adm DB if license details exist - if so load them.  Need to modify compare_images_v4 and process_list
    # with new logic to get password license details.
    print(_machine_uuid,root_device,_root_fs_uuid,product_uuid,mysql_password)


with open("/home/sam/license.bin", "rb") as license_file:
    encrypted_license = license_file.read()

    f = Fernet(key)
    try:
        decrypted_license = f.decrypt(encrypted_license)
        license_details = json.loads(decrypted_license.replace("'", "\""))
        print("License Details:")
        print(json.dumps(license_details, indent=4))
    except InvalidToken:
        print("Invalid license file or unable to decrypt.")