![Banner (Before and after)](assets/banner.png)

# sumi-dnd-ingest

`sumi-dnd-ingest` is the backend for the Realms Unknown skill database. It is part of the Sumi-DND project, a Canva-to-query, end-to-end pipeline for Realms Unknown. It is powered by controlled AI vision and structured LLM outputs.

This pipeline aims to answer player questions such as:

1. Where does this keyword appear?
2. Of all the skills in the campaign, is there one with a combination of these effects?
3. Of all the skills with this effect, which one might suit my playstyle best?

## Links

| Subject | List |
| :--- | :---|
| Dependencies | [Media for dm/](https://drive.google.com/drive/u/1/folders/1zZixfmZYeETFU3_8plNsSCOCGb-4USUY) |
| Sumi-DND | [sumi-dnd-ingest](https://github.com/tristan-bonaobra/sumi-dnd-ingest) • [sumi-dnd-cli](https://github.com/tristan-bonaobra/sumi-dnd-cli) • [Realms Unknown](https://canva.link/8db9uozl15hiybu) |
| Main Tools | [ollama](https://github.com/ollama/ollama) • [pydantic](https://github.com/pydantic/PYDANTIC) • [pdfplumber](https://github.com/jsvine/pdfplumber) • [sqlalchemy](https://github.com/sqlalchemy/sqlalchemy) • [loguru](https://github.com/delgan/loguru) 
| AI / LLM | [Gemma 3 4B](https://huggingface.co/google/gemma-3-4b-it) • [Llama 3.2 3B](https://huggingface.co/meta-llama/Llama-3.2-3B) |

## Usage guide

Use this program to launch your own database.

1. Prepare an admin role for an empty Postgres database.
2. Launch Ollama, pull the required models, and keep it running in the background.

```powershell
ollama pull gemma3:4b
ollama pull llama3.2:3b
```

3. Download and run the latest release on GitHub.
4. Paste the link for the admin role and hit Enter.

For local development, first download the required media into a new folder called `dm`. Make sure to use the compatible version.

## Pipeline

First, the required media is manually provided by the developer. This media includes the original Canva extracted as a PDF, plus templates manually pre-picked from a collection of all images in the comprehensive PDF. At runtime, `ocr_image_extractor` goes through every image in the PDF to find the ones that match the ratio of the provided class template. For each matching image, it saves the image plus an area to its right as wide as the provided skill template. Conveniently, all class and skill cards use a matching image for their background, and skill cards are always lined up next to their parent class. After that, `ocr_vision` goes through all the saved class overviews while Gemma 3 4B prints the information into structured dictionaries. `ocr_insert` inserts these dictionaries, along with any bracketed keywords detected in skill descriptions, into the database. Once all class overviews have been scanned and their information inserted, `tag_insert` goes through every skill for Llama 3.2 3B to apply tags, picking from a prewritten set of effect and target type tags. `db/` handles all connection to the Postgres database.

## Architecture and design decisions

This program uses small models on your local machine. This saves on token management and API fees at the cost of speed and—to a less significant extent, given the scope of application—quality. Thanks to native Pydantic-Ollama integration at the token level, the AI cannot output an invalid format.

The program resets the database completely on re-run. This is to keep the database clean during testing, as it is but a translation layer for the true source of data. Rest assured, users are warned not to connect to anything valuable.

The process can take a long time, often surpassing 30 minutes, especially on lower-end devices. This is due to the image processing and local inference involved.

The program accepts a small margin of error when searching for class cards by their ratio. It does not automatically use Canva's REST API to extract the live page. I decided on static snapshots for the sake of stability.

## Gallery

<table>
  <tr valign="bottom">
    <td align="center" width="33%">
      <img src="assets/dm_media.png" alt="Image 1" width="100%" />
      <br />
      <sub><i>Example dm/ media</i></sub>
    </td>
    <td align="center" width="33%">
      <img src="assets/extracted_images.png" alt="Image 2" width="100%" />
      <br />
      <sub><i>Example image extracts</i></sub>
    </td>
    <td align="center" width="33%">
      <img src="assets/output.png" alt="Image 3" width="100%" />
      <br />
      <sub><i>Example terminal output</i></sub>
    </td>
  </tr>
</table>

## Credits

Tristan Bonaobra (Author)

Zedryck Pugayan (Creative Director)