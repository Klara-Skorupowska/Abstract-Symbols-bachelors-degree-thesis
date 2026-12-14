import shutil
from pathlib import Path


def copy_pictures_flat_folder(
    source_dir: str,
    dest_dir: str,
    target_name: str = "pictures",
    allowed_files: list[str] | None = None,
) -> None:
    src_path = Path(source_dir).resolve()
    dst_path = Path(dest_dir).resolve()

    if not src_path.is_dir():
        raise FileNotFoundError(f"Source directory does not exist: {src_path}")

    if dst_path == src_path or src_path in dst_path.parents:
        raise ValueError("Destination directory cannot be inside the source directory.")

    allowed_set = set(allowed_files) if allowed_files is not None else None

    for folder in src_path.rglob("*"):
        if folder.is_dir() and folder.name == target_name:
            # Use folder.parent so the "pictures" folder itself is omitted
            parent_rel_path = folder.parent.relative_to(src_path)
            target_dst = dst_path / parent_rel_path

            if allowed_set is None:
                # Copy contents of "pictures" directly into the parent's destination folder
                shutil.copytree(folder, target_dst, dirs_exist_ok=True)
                print(f"Copied contents of {folder.relative_to(src_path)} -> {parent_rel_path}")
            else:
                for file in folder.rglob("*"):
                    if file.is_file() and file.name in allowed_set:
                        # Preserve any sub-structure inside "pictures", but skip "pictures" itself
                        rel_inside_pictures = file.relative_to(folder)
                        file_dst = target_dst / rel_inside_pictures

                        file_dst.parent.mkdir(parents=True, exist_ok=True)
                        if not file_dst.exists() or file.stat().st_mtime > file_dst.stat().st_mtime: # re-writes only new ones
                            shutil.copy2(file, file_dst)
                        print(f"Copied: {file.relative_to(src_path)} -> {file_dst.relative_to(dst_path)}")


if __name__ == "__main__":
    copy_pictures_flat_folder(
        source_dir=r"C:\Users\klara\source\repos\LicencjatKogni\logs\EXPERIMENTS",
        dest_dir=r"C:\Users\klara\OneDrive\Moje_pliki\Studia\LicencjatKogni_text\latex\pictures\experiments",
        allowed_files=["skill_causal_graph.png", "symbol_skill_matrix.png"],
    )