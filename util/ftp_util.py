import ftplib

def connect_ftp(url: str, path: str) -> ftplib.FTP:
    """
    Connects to an FTP server and navigates to the specified directory.

    Args:
        url (str): The FTP server URL.
        path (str): The path to the directory to navigate to after connecting.

    Returns:
        ftplib.FTP: The FTP connection object.

    Raises:
        ftplib.all_errors: If there's an issue with the connection or login.
    """
    try:
        ftp_conn = ftplib.FTP(url)
        ftp_conn.login()
        ftp_conn.cwd(path)
        return ftp_conn
    
    except ftplib.all_errors as e:
        print(f"Error connecting to FTP server: {e}")
        raise


def download_file_ftp(ftp_conn: ftplib.FTP, filename: str, file_path: str) -> None:
    """
    Downloads a file from an FTP server and saves it locally.

    Args:
        ftp_conn (ftplib.FTP): The FTP connection object.
        filename (str): The name of the file to download.
        file_path (str): The local file path where the file should be saved.

    Raises:
        Excpetion: If there is a unexpected error while downloading a file.
    """
    try:
        with open(file_path, 'wb') as f:
            ftp_conn.retrbinary(f"RETR {filename}", f.write)
        print(f"File {filename} downloaded successfully.")
   
    except Exception as e:
        print(f"Unexpected error while downloading file {filename}: {e}")
        raise
    
    finally:
        ftp_conn.quit()  # Ensure the FTP connection is closed