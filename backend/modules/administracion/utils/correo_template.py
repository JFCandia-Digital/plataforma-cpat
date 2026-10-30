
def agregar_firma_correos(html_body):

    url_imagen_firma = 'https://cms-cpat-prod.s3-us-west-2.amazonaws.com/uploads/' \
                        'filer_public_thumbnails/filer_public/b5/b5/' \
                        'b5b5761d-0836-4f7f-b992-545e20c13fba/' \
                        'cpat-blanco.png__850x250_q85_height-250_subsampling-2_width-850.png'

    html_retorno = f'<div style="border: 1px solid #ddd; border-radius: 8px; ' \
                    f'padding: 16px; max-width: 100%; font-family: Arial, ' \
                    f'sans-serif; color: #333;"> {html_body} ' \
                    f'<p><span style="color: rgb(0, 0, 0);">Equipo de procedimientos ' \
                    f'administrativos y tramitaciones<br>Secretaría de Gobierno Digital<br>' \
                    f'Ministerio de Hacienda<br>' \
                    f'</span></p><p><a href="https://cpat.gob.cl/" target="_blank" >' \
                    f'<img src={url_imagen_firma} height="100px" style="background:#0a3f75"></a></p><div>'

    return html_retorno
