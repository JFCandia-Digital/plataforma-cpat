import boto3
import json, os, logging
from urllib.parse import urlparse
import botocore

iam = boto3.client('iam')

logging.getLogger().setLevel(logging.INFO)

CLUSTER_NAME = os.getenv('CLUSTER_NAME','cipa-eks-dev-cluster')
ACCOUNT_ID = os.getenv('ACCOUNT_ID',690440471984)
POLICY_NAME = "contenidos"
ROLE_NAME = "contenidos-s3"
NAMESPACE=os.getenv('NAMESPACE','default')
ENVIRONMENT=os.getenv('ENVIROMENT','test')


class IAMPolicyEKS(object):

    def __init__(self,clustername,serviceaccount,policy_name,role_name,account_id,namespace='default'):
        self.clustername = clustername
        self.policy_name = policy_name
        self.role_name = role_name
        self.serviceaccount = serviceaccount
        self.namespace = namespace
        self.account_id = account_id

    def deploy(self):
        try:
            self.create()
        except Exception as e:
            self.destroy()

    def create(self):
        oidc_url = get_oidc(self.clustername)
        parts = urlparse(oidc_url)
       
        policy_arn = create_policies(self.policy_name)

        policy_document = create_trusted_relation(oidc_id=f"{parts.netloc}{parts.path}",
                                                    namespace=self.namespace,
                                                  serviceaccount=self.serviceaccount,
                                                  account=self.account_id)

        create_attachment(role_name=self.role_name,
                          policy_arn=policy_arn,
                          policy_document=policy_document)

    def destroy(self):
        pass


def get_oidc(clustername):
    """
    Obtiene el oidc ID relacionado con el cluster que 
    se requiere crear el principal para EKS
    """
    eks = boto3.client('eks')
    result = eks.describe_cluster(name=clustername)
    logging.info('REcuperando oidc')
    try:
        if result is not None:
            identity = result['cluster']['identity']
            oidc = identity['oidc']['issuer']
            return oidc
    except Exception as e:
        logging.exception(f"Error al obtener OIDC desde {clustername}")
        return None


def create_policies(policy_name):
    #TODO: Crear un loop    para cargar policies.
    """
    Crea una policy desde un archivo con los permisos necesarios sobre
    servicios de AWS.
    """
    policy = None
    response = None
    policy_arn = None

    with open('service_policy.json','r') as f:
        policy = f.read()
        try:
            response = iam.create_policy(
                PolicyName=policy_name,
                PolicyDocument=policy
            )
        except Exception as e:
            logging.error(e)
            #TODO controlar en caso de que existe.
            return
        logging.info(f"Policy creada")
        
        policy_arn = response['Policy']['Arn']
        logging.info(policy_arn)
        logging.debug(response)
        return policy_arn

def create_attachment(role_name,policy_arn,policy_document):

    logging.info('Creando role y policy')
    response = iam.create_role(
        RoleName = role_name,
        AssumeRolePolicyDocument = json.dumps(policy_document)
    )
    role_arn = response['Role']['Arn']
    logging.info(f"Role: {role_arn}")
    logging.debug(response)

    logging.info("Attach polocy")
    response = iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn=policy_arn
    )
   
    return response

def create_trusted_relation(oidc_id, account, namespace="default",serviceaccount="sa"):

    stm = {
        "Version": "2012-10-17",
        "Statement": [ {
        "Effect": "Allow",
        "Principal": {
            "Federated": f"arn:aws:iam::{account}:oidc-provider/{oidc_id}"
        },
            "Action": "sts:AssumeRoleWithWebIdentity",
            "Condition": {
                "StringEquals": {
                    f"{oidc_id}:aud": "sts.amazonaws.com",
                    f"{oidc_id}:sub": f"system:serviceaccount:{namespace}:{serviceaccount}"
                }
            }
        } ]
    }

    logging.debug(json.dumps(stm))
    return stm


